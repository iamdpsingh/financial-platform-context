# Supplied quantitative ML/AI reference — 2026-12-04

Source: the user's attachment beginning “For quantitative trading, the best approach is not a single ML or AI technique…”, supplied alongside the request to add components 79/80. This is a cleaned transcription of its substantive suggestions, not independent research or a specification. Pasted Mermaid styling was removed and its diagram converted to a sequence. The rankings, “best” labels, algorithm suitability and research attributions below are unverified source assertions. No additional components or platform rename are implied; “ArthaVenture” occurs in the source but has not replaced the confirmed platform name.

The source advocates combining specialized prediction, strategy discovery, portfolio optimization, risk and execution techniques, rather than selecting a single AI approach for every task. The two confirmed additions are **79 — RL-Based Market Maker** and **80 — Deep Hedging for Options**. Their proposed acceptance gates are in [the roadmap](../../ROADMAP.md).

## Intended use — future development

On 2026-12-04 the user confirmed that these notes and the linked source repositories should be kept in the shared context for use in relevant future component or project development. Consult them when choosing suitable techniques and implementation references; decide applicability, algorithms and evaluation within the future task's agreed scope. This is retained development guidance, not an instruction to modify existing components now or use every technique in every project. It does not establish that the listed methods are already implemented or that their rankings and research claims are verified.

## Supplied technique ranking

Order and priorities reproduce the source's suggestions, not an adopted implementation order.

| Rank | Technique | Suggested application | Source priority |
| --- | --- | --- | --- |
| 1 | Supervised learning | Return prediction and alpha generation | Essential |
| 2 | Statistical machine learning | Statistical arbitrage and factor modelling | Essential |
| 3 | Ensemble learning | Combine predictive models | Essential |
| 4 | Deep learning | Complex market patterns | Very high |
| 5 | Reinforcement learning | Execution and dynamic position sizing | Very high |
| 6 | Unsupervised learning | Market regime detection | Very high |
| 7 | Probabilistic learning | Risk and uncertainty | Very high |
| 8 | Online learning | Adaptation to changing conditions | High |
| 9 | Self-supervised learning | Representations from market data | High |
| 10 | Evolutionary computation | Strategy discovery | High |
| 11 | Graph neural networks | Cross-asset relationships | High |
| 12 | Multi-agent RL | Strategy coordination and market simulation | Advanced |
| 13 | Causal ML | Economic cause-and-effect analysis | Advanced |
| 14 | Continual learning | Controlled adaptation | Advanced |
| 15 | Transfer learning | Transfer across markets | Advanced |
| 16 | Adversarial learning | Stress and robustness | Advanced |
| 17 | Neuro-symbolic AI | ML plus financial rules | Advanced |
| 18 | Generative AI | Research, sentiment and extraction | Supporting |

## Supplied application/algorithm suggestions

| Application | Candidate methods named in the source |
| --- | --- |
| Alpha generation | LightGBM, XGBoost, CatBoost |
| Time-series forecasting | Temporal Fusion Transformer, TCN, LSTM |
| Market regimes | Hidden Markov Models, Bayesian Change Point Detection |
| Statistical arbitrage | Kalman filter, PCA, cointegration |
| Portfolio optimization | Convex optimization, HRP, constrained RL |
| Trade execution | PPO, SAC, offline RL |
| Market making | SAC, PPO, stochastic control |
| Volatility | GARCH, EGARCH, neural networks |
| Strategy discovery | Genetic programming, Bayesian optimization |
| Cross-asset analysis | GNN, Graph Attention Networks |
| Risk | Monte Carlo, CVaR, Extreme Value Theory |
| Sentiment | FinBERT, transformers |
| Market simulation | Multi-agent systems, MARL |
| Uncertainty | Bayesian ML, quantile regression |

## Supplied RL suggestions and cautions

| Method | Suggested application in the attachment |
| --- | --- |
| PPO | Trading policy optimization |
| SAC | Continuous position sizing |
| TD3 | Portfolio allocation |
| DQN | Discrete trading actions |
| CQL | Conservative offline learning |
| IQL | Learning from historical data |
| MARL | Market simulation and coordination |
| Hierarchical RL | Multi-level decisions |
| Model-based RL | Simulation-based planning |
| Constrained RL | Risk-constrained decisions |

The attachment frames RL as a sequential decision technique rather than a universally superior price predictor. It flags non-stationarity, unrealistic execution simulation, transaction costs and generalization as evaluation concerns. None of the named methods has been chosen for component 79 or 80.

## Supplied architecture sketch

Market and alternative data → market intelligence → alpha generation → market regime detection → strategy ensemble → portfolio optimization → independent risk engine → RL execution engine → broker/exchange → performance monitoring → controlled learning and validation.

This describes the pasted diagram; it is not the current verified dependency graph, an authorized broker connection, or a replacement for existing component boundaries. Learned proposals must remain subject to independent risk controls in any future design.

## Supplied learning sequence

1. Financial mathematics, probability, statistics and stochastic processes.
2. Statistical ML and supervised learning.
3. Ensemble learning and time-series modelling.
4. Deep learning and self-supervised learning.
5. Portfolio and mathematical optimization.
6. RL and offline RL.
7. Evolutionary computation and Bayesian optimization.
8. Graph neural networks.
9. Multi-agent RL.
10. Continual learning and causal ML.

The source recommends a hybrid system combining statistical models, ML, deep learning, RL and deterministic risk controls. It also calls for transaction-cost modelling, walk-forward validation, untouched out-of-sample testing and paper trading before live deployment, and warns about backtest overfitting. These are retained as evaluation considerations; future measurable thresholds and data splits must be specified before experiments. They are not evidence that existing or planned models have passed empirical validation.

## Citation status and next design work

The source attributes an empirical asset-pricing observation to Gu, Kelly and Xiu and lists only the bare domains `nber.org`, `mdpi.com` and `escholarship.org`. Exact papers, URLs, dates and supporting passages were not supplied or verified in this scope-recording task. Do not cite these domain fragments as established evidence or infer universal performance from them. Research primary sources when selecting the implementation and evaluation design.

The attachment does not provide a deep-hedging specification. For component 80, option types, market dynamics, tradable hedge instruments, cost/funding model, risk objective, constraints, neural architecture, training regime, reference hedge and evaluation datasets remain to be chosen. For component 79, venue/book mechanics, quote/action space, observations, reward, simulator calibration, training algorithm and independent evaluation remain to be chosen. Each component must contain actual learned-policy training and evaluation to satisfy its proposed roadmap scope; model validity and software correctness require distinct evidence.

## Additional user-supplied repositories

On 2026-12-04 the user also supplied FinceptTerminal, Stefan Jansen's Machine Learning for Trading, and Awesome Quant. Their canonical links, suggested investigation areas and reuse boundaries are recorded in [the master reference list](../../MASTER_SCOPE.md#additional-source-repositories). These provide further inspiration and research leads, without changing the 80-component scope or selecting algorithms for 79/80.
