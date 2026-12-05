"""PyTorch Actor-Critic PPO inventory-aware market-making policy under independent risk controls."""

import numpy as np
import torch
from torch.distributions import Categorical

from .engine import ACTIONS, Config, Market, episode


class ActorCritic(torch.nn.Module):
    """Shared-trunk MLP Actor-Critic over continuous market-maker state features."""

    def __init__(self, hidden: int = 32):
        super().__init__()
        self.trunk = torch.nn.Sequential(
            torch.nn.Linear(4, hidden),
            torch.nn.Tanh(),
            torch.nn.Linear(hidden, hidden),
            torch.nn.Tanh(),
        )
        self.policy_head = torch.nn.Linear(hidden, len(ACTIONS))
        self.value_head = torch.nn.Linear(hidden, 1)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.trunk(x)
        return self.policy_head(h), self.value_head(h).squeeze(-1)


def _state_features(market: Market) -> list[float]:
    cfg = market.config
    inv_norm = market.inventory / max(1, cfg.inventory_limit)
    trend = float((market.mid > market.previous_mid) - (market.mid < market.previous_mid))
    t_frac = market.time / max(1, cfg.horizon)
    cash_pnl = (market.cash - cfg.initial_cash) / max(1.0, cfg.initial_mid * cfg.inventory_limit)
    return [inv_norm, trend, t_frac, max(-2.0, min(2.0, cash_pnl))]


def train_ppo_market_maker(
    config: Config,
    *,
    epochs: int = 12,
    episodes_per_epoch: int = 8,
    gamma: float = 0.99,
    gae_lambda: float = 0.95,
    clip_eps: float = 0.2,
    lr: float = 3e-3,
    hidden: int = 32,
    seed: int = 42,
    eval_seeds: list[int] | None = None,
) -> dict:
    """Train a PyTorch PPO quoting policy inside Market with Risk.permit always enforced."""
    if epochs < 1 or episodes_per_epoch < 1 or not 0 < clip_eps < 0.5:
        raise ValueError("Invalid PPO training hyperparameters")
    torch.manual_seed(seed)
    model = ActorCritic(hidden=hidden)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    epoch_history = []
    for ep_idx in range(epochs):
        obs_buf, act_buf, logp_buf, ret_buf, adv_buf, val_buf = [], [], [], [], [], []
        ep_objs = []
        for rollout_i in range(episodes_per_epoch):
            market = Market(config, seed + ep_idx * episodes_per_epoch + rollout_i)
            ep_obs, ep_act, ep_logp, ep_rew, ep_val = [], [], [], [], []
            while market.time < config.horizon:
                feat = torch.tensor([_state_features(market)], dtype=torch.float32)
                with torch.no_grad():
                    logits, value = model(feat)
                    dist = Categorical(logits=logits)
                    action = int(dist.sample().item())
                    logp = float(dist.log_prob(torch.tensor(action)).item())
                _, reward, _ = market.step(action)
                ep_obs.append(_state_features(market) if False else feat.squeeze(0).tolist())
                ep_act.append(action)
                ep_logp.append(logp)
                ep_rew.append(float(reward))
                ep_val.append(float(value.item()))
            ep_objs.append(market.result()["objective"])

            # Compute GAE advantages & returns
            gae = 0.0
            next_val = 0.0
            ep_adv = [0.0] * len(ep_rew)
            ep_ret = [0.0] * len(ep_rew)
            for t in reversed(range(len(ep_rew))):
                delta = ep_rew[t] + gamma * next_val - ep_val[t]
                gae = delta + gamma * gae_lambda * gae
                ep_adv[t] = gae
                ep_ret[t] = gae + ep_val[t]
                next_val = ep_val[t]

            obs_buf.extend(ep_obs)
            act_buf.extend(ep_act)
            logp_buf.extend(ep_logp)
            ret_buf.extend(ep_ret)
            adv_buf.extend(ep_adv)
            val_buf.extend(ep_val)

        t_obs = torch.tensor(obs_buf, dtype=torch.float32)
        t_act = torch.tensor(act_buf, dtype=torch.long)
        t_old_logp = torch.tensor(logp_buf, dtype=torch.float32)
        t_ret = torch.tensor(ret_buf, dtype=torch.float32)
        t_adv = torch.tensor(adv_buf, dtype=torch.float32)
        if t_adv.std() > 1e-8:
            t_adv = (t_adv - t_adv.mean()) / (t_adv.std() + 1e-8)

        for _ in range(4):
            logits, values = model(t_obs)
            dist = Categorical(logits=logits)
            new_logp = dist.log_prob(t_act)
            ratio = torch.exp(new_logp - t_old_logp)
            surr1 = ratio * t_adv
            surr2 = torch.clamp(ratio, 1.0 - clip_eps, 1.0 + clip_eps) * t_adv
            actor_loss = -torch.min(surr1, surr2).mean()
            critic_loss = 0.5 * ((values - t_ret) ** 2).mean()
            entropy = dist.entropy().mean()
            loss = actor_loss + critic_loss - 0.01 * entropy
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

        epoch_history.append(
            {
                "epoch": ep_idx + 1,
                "mean_objective": float(np.mean(ep_objs)),
            }
        )

    # Evaluate deterministic greedy PPO policy on held-out seeds vs inventory_skew & symmetric
    test_seeds = eval_seeds if eval_seeds is not None else list(range(5000, 5020))
    ppo_results, skew_results, sym_results = [], [], []
    for s in test_seeds:
        m = Market(config, s)
        with torch.no_grad():
            while m.time < config.horizon:
                feat = torch.tensor([_state_features(m)], dtype=torch.float32)
                logits, _ = model(feat)
                act = int(torch.argmax(logits, dim=-1).item())
                m.step(act)
        ppo_results.append(m.result())
        skew_results.append(episode(config, s, baseline="inventory_skew"))
        sym_results.append(episode(config, s, baseline="symmetric"))

    return {
        "algorithm": "pytorch_ppo",
        "epochs": epochs,
        "history": epoch_history,
        "evaluation": {
            "seed_count": len(test_seeds),
            "ppo_mean_objective": float(np.mean([r["objective"] for r in ppo_results])),
            "ppo_mean_pnl": float(np.mean([r["pnl_ticks"] for r in ppo_results])),
            "ppo_stopped_fraction": float(np.mean([float(r["risk_stopped"]) for r in ppo_results])),
            "inventory_skew_mean_objective": float(np.mean([r["objective"] for r in skew_results])),
            "symmetric_mean_objective": float(np.mean([r["objective"] for r in sym_results])),
        },
        "weights": {
            "trunk_0_weight": model.trunk[0].weight.detach().tolist(),
            "trunk_0_bias": model.trunk[0].bias.detach().tolist(),
            "policy_weight": model.policy_head.weight.detach().tolist(),
            "policy_bias": model.policy_head.bias.detach().tolist(),
        },
    }
