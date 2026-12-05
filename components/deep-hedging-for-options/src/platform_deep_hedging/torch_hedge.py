"""PyTorch deep hedging under Heston stochastic volatility and CVaR / entropic tail-risk objectives."""

import math

import numpy as np
import torch

from .market import Config, paths, premium, price_delta


def heston_paths(
    config: Config,
    seed: int,
    count: int,
    *,
    v0: float = 0.04,
    kappa: float = 2.0,
    theta: float = 0.04,
    vol_of_vol: float = 0.3,
    rho: float = -0.5,
) -> np.ndarray:
    """Generate full-truncation Euler Heston stochastic-volatility spot paths."""
    if v0 <= 0 or kappa <= 0 or theta <= 0 or vol_of_vol <= 0 or abs(rho) >= 1.0:
        raise ValueError("Invalid Heston dynamics parameters")
    rng = np.random.default_rng(seed)
    dt = config.maturity / config.steps
    mu = config.rate if config.drift is None else config.drift
    spots = np.empty((count, config.steps + 1), dtype=float)
    spots[:, 0] = config.spot
    v = np.full(count, v0, dtype=float)
    for t in range(config.steps):
        z1 = rng.standard_normal(count)
        z2 = rho * z1 + math.sqrt(1.0 - rho * rho) * rng.standard_normal(count)
        v_pos = np.maximum(v, 0.0)
        spots[:, t + 1] = spots[:, t] * np.exp((mu - 0.5 * v_pos) * dt + np.sqrt(v_pos * dt) * z1)
        v = np.maximum(
            v + kappa * (theta - v_pos) * dt + vol_of_vol * np.sqrt(v_pos * dt) * z2, 0.0
        )
    return spots


class TorchHedgeNet(torch.nn.Module):
    """Differentiable two-hidden-layer PyTorch policy mapping state -> bounded target shares."""

    def __init__(self, hidden: int = 16):
        super().__init__()
        self.net = torch.nn.Sequential(
            torch.nn.Linear(4, hidden),
            torch.nn.Tanh(),
            torch.nn.Linear(hidden, hidden),
            torch.nn.Tanh(),
            torch.nn.Linear(hidden, 1),
            torch.nn.Tanh(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x).squeeze(-1)


def _simulate_torch_pnl(
    config: Config,
    model: TorchHedgeNet | None,
    spot_paths: np.ndarray,
    *,
    baseline: str = "delta",
) -> dict:
    """Differentiable PyTorch rollout with transaction costs, funding spread, and Risk projection."""
    count = spot_paths.shape[0]
    t_spots = torch.tensor(spot_paths, dtype=torch.float32)
    cash = torch.full((count,), premium(config), dtype=torch.float32)
    prev = torch.zeros((count,), dtype=torch.float32)
    k = config.cost_bps / 10000.0
    dt = config.maturity / config.steps
    turnover = torch.zeros((count,), dtype=torch.float32)
    tx_costs = torch.zeros((count,), dtype=torch.float32)

    for step in range(config.steps):
        s_t = t_spots[:, step]
        tau = config.maturity - step * dt
        capacity = torch.minimum(
            torch.tensor(config.max_position, dtype=torch.float32),
            torch.tensor(config.max_notional, dtype=torch.float32) / s_t,
        )
        if model is not None:
            feats = torch.stack(
                [
                    torch.log(s_t / config.strike),
                    torch.full_like(s_t, tau / config.maturity),
                    torch.full_like(s_t, config.volatility * math.sqrt(tau)),
                    prev / config.max_position,
                ],
                dim=-1,
            )
            proposed = capacity * model(feats)
            target = torch.clamp(proposed, -capacity, capacity)
        elif baseline == "delta":
            np_delta = price_delta(config, spot_paths[:, step], tau)[1]
            target = torch.clamp(torch.tensor(np_delta, dtype=torch.float32), -capacity, capacity)
        else:
            target = torch.zeros_like(s_t)

        trade = target - prev
        fee = k * torch.abs(trade) * s_t
        cash = cash - trade * s_t - fee
        borrow = torch.clamp(-cash, min=0.0)
        cash = cash * math.exp(config.rate * dt) - borrow * (
            math.exp(config.borrowing_spread * dt) - 1.0
        )
        turnover = turnover + torch.abs(trade)
        tx_costs = tx_costs + fee
        prev = target

    s_T = t_spots[:, -1]
    liq_fee = k * torch.abs(prev) * s_T
    cash = cash + prev * s_T - liq_fee
    if config.option == "call":
        payoff = torch.clamp(s_T - config.strike, min=0.0)
    else:
        payoff = torch.clamp(config.strike - s_T, min=0.0)
    pnl = cash - payoff
    return {"pnl": pnl, "turnover": turnover, "tx_costs": tx_costs + liq_fee}


def _risk_loss(
    pnl: torch.Tensor, objective: str, cvar_alpha: float = 0.05, risk_aversion: float = 0.1
) -> torch.Tensor:
    losses = -pnl
    if objective == "cvar":
        k_tail = max(1, int(math.ceil(cvar_alpha * len(losses))))
        top_losses, _ = torch.topk(losses, k_tail)
        return top_losses.mean() + 0.05 * (losses**2).mean()
    if objective == "entropic":
        # Normalized log-sum-exp exponential utility risk measure
        scaled = risk_aversion * losses
        m = torch.max(scaled)
        return (m + torch.log(torch.mean(torch.exp(scaled - m)))) / risk_aversion
    if objective == "mse":
        return (losses**2).mean()
    raise ValueError(f"Unsupported deep hedging objective '{objective}'")


def train_torch_deep_hedger(
    config: Config,
    *,
    dynamics: str = "heston",
    objective: str = "cvar",
    epochs: int = 30,
    train_count: int = 128,
    eval_count: int = 128,
    lr: float = 0.01,
    seed: int = 1000,
    cvar_alpha: float = 0.10,
) -> dict:
    """Train a PyTorch deep hedger under GBM or Heston dynamics and compare against delta/none."""
    if dynamics not in {"gbm", "heston"}:
        raise ValueError("dynamics must be 'gbm' or 'heston'")
    torch.manual_seed(seed)
    model = TorchHedgeNet(hidden=config.hidden)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    gen = heston_paths if dynamics == "heston" else paths
    train_spots = gen(config, seed, train_count)
    eval_spots = gen(config, seed + 10_000, eval_count)

    history = []
    for epoch in range(1, epochs + 1):
        sim = _simulate_torch_pnl(config, model, train_spots)
        loss = _risk_loss(sim["pnl"], objective, cvar_alpha=cvar_alpha)
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        optimizer.step()
        history.append({"epoch": epoch, "loss": float(loss.item())})

    def summarize(sim_out: dict) -> dict:
        pnl = sim_out["pnl"].detach().numpy()
        losses = -pnl
        tail_n = max(1, int(math.ceil(cvar_alpha * len(losses))))
        cvar = float(np.mean(np.sort(losses)[-tail_n:]))
        return {
            "mean_pnl": float(np.mean(pnl)),
            "rmse_pnl": float(np.sqrt(np.mean(pnl**2))),
            "cvar_loss": cvar,
            "mean_turnover": float(sim_out["turnover"].detach().mean().item()),
        }

    with torch.no_grad():
        neural_eval = summarize(_simulate_torch_pnl(config, model, eval_spots))
        delta_eval = summarize(_simulate_torch_pnl(config, None, eval_spots, baseline="delta"))
        none_eval = summarize(_simulate_torch_pnl(config, None, eval_spots, baseline="none"))

    return {
        "framework": "pytorch",
        "dynamics": dynamics,
        "objective": objective,
        "epochs": epochs,
        "initial_loss": history[0]["loss"],
        "final_loss": history[-1]["loss"],
        "evaluation": {
            "neural": neural_eval,
            "delta": delta_eval,
            "none": none_eval,
        },
    }
