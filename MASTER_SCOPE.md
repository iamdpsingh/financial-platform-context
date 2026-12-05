# Master Scope — Global Financial Intelligence & Quantitative Trading Platform

Source: user-provided master list, received 2026-12-03. This document retains only the component list, functionality, and inspiration. Original IDs 01–78 and component names are preserved. On 2026-12-04 the user added 79 — RL-Based Market Maker and 80 — Deep Hedging for Options, bringing the scope to 80 components at that point. The user subsequently added full standalone project components 81–83 on the same date; the scope at that point was 83 components. Current scope is **95 components/projects**, including twelve full standalone fintech projects added at the same level on 2026-12-05. The accompanying ML/AI notes are [reference material](docs/research/quantitative-ml-reference-2026-12-04.md), not an adopted algorithm ranking or additional component list.

## **1. Global Intelligence**

| ID | System                           | Primary functionality                                                                   |
| -- | -------------------------------- | --------------------------------------------------------------------------------------- |
| 01 | Global News Intelligence         | Worldwide news monitoring and event classification.                                     |
| 02 | Geopolitical Intelligence        | Wars, elections, sanctions and international relations.                                 |
| 03 | Global Event Impact Engine       | Analyse direct and indirect financial consequences of global events.                    |
| 04 | Global Economic Contagion Engine | Identify how economic shocks propagate across countries and markets.                    |
| 05 | Supply Chain Intelligence        | Map global supply chains and corporate dependencies.                                    |
| 06 | Regulatory Intelligence          | Monitor laws, regulations, sanctions and government policies.                           |
| 07 | Alternative Data Intelligence    | Analyse shipping, satellite-derived, employment and search-trend data.                  |
| 08 | Financial News Verification      | Verify sources, contradictory information and potentially misleading news.              |
| 09 | Financial Knowledge Graph        | Establish relationships between companies, countries, events, institutions and markets. |

## **2. Economic Intelligence**

| ID | System                       | Primary functionality                                         |
| -- | ---------------------------- | ------------------------------------------------------------- |
| 10 | Macroeconomic Intelligence   | GDP, employment, inflation, productivity and economic growth. |
| 11 | Monetary Policy Intelligence | Central banks, interest rates and monetary policy decisions.  |
| 12 | Currency Intelligence        | Exchange rates, currency movements and economic exposure.     |
| 13 | Personal Inflation Tracker   | Receipt-based inflation analysis compared with official CPI.  |
| 14 | Economic Forecasting         | Statistical forecasting of economic indicators.               |
| 15 | Global Economic Observatory  | Compare economic conditions across countries.                 |

## **3. Corporate and Investment Intelligence**

| ID | System                              | Primary functionality                                                                                                     |
| -- | ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| 16 | Corporate Fundamental Analysis      | Financial statements, profitability, debt and company performance.                                                        |
| 17 | Financial Filing Intelligence       | Automated analysis of SEC, NSE and BSE disclosures.                                                                       |
| 18 | Insider Cluster-Buy Radar           | Detect concentrated buying activity among corporate insiders.                                                             |
| 19 | Institutional Holding Intelligence  | Track institutional ownership and portfolio changes.                                                                      |
| 20 | Earnings Call Intelligence          | Analyse earnings transcripts, management statements and financial sentiment.                                              |
| 21 | Earnings Call Stress Detector       | Investigate vocal and linguistic stress indicators without assuming they reliably establish deception or predict returns. |
| 22 | Financial Valuation Engine          | DCF, comparable-company analysis and valuation scenarios.                                                                 |
| 23 | Bull vs. Bear AI Debate             | Independent AI agents develop and evaluate opposing investment arguments.                                                 |
| 24 | Financial Research Report Generator | Generate evidence-backed company, industry and economic research reports.                                                 |

## **4. Market Intelligence**

| ID | System                          | Primary functionality                                               |
| -- | ------------------------------- | ------------------------------------------------------------------- |
| 25 | Equity Market Intelligence      | Stock prices, volumes, sectors and market performance.              |
| 26 | Commodity Intelligence          | Energy, metals and agricultural markets.                            |
| 27 | Fixed Income Intelligence       | Government bonds, corporate bonds and yield curves.                 |
| 28 | Derivatives Analytics           | Options, futures, Greeks and implied volatility.                    |
| 29 | Cross-Asset Intelligence        | Relationships between equities, currencies, commodities and bonds.  |
| 30 | Market Regime Detection         | Identify bullish, bearish, volatile and sideways market conditions. |
| 31 | Market Sentiment Intelligence   | Analyse financial news and public market sentiment.                 |
| 32 | Market Microstructure Analytics | Order books, liquidity, spreads and execution quality.              |

## **5. Autonomous Quantitative Research Desk**

Inspired by the `ath-quant-desk` concept.

| ID | System                 | Primary functionality                                          |
| -- | ---------------------- | -------------------------------------------------------------- |
| 33 | Strategy Scout         | Discover quantitative trading hypotheses.                      |
| 34 | Strategy Designer      | Convert hypotheses into formal trading strategies.             |
| 35 | Strategy Analyst       | Assess strategy logic, assumptions and supporting evidence.    |
| 36 | Strategy Builder       | Implement reproducible trading algorithms.                     |
| 37 | Strategy Verifier      | Audit strategy implementation and trade execution.             |
| 38 | Quantitative Validator | Conduct independent statistical and out-of-sample validation.  |
| 39 | Strategy Registry      | Store versioned strategies, parameters and validation results. |
| 40 | Head of Desk           | Coordinate agents, research activities and reporting.          |

## **6. Trading and Exchange Infrastructure**

| ID | System                         | Primary functionality                                            |
| -- | ------------------------------ | ---------------------------------------------------------------- |
| 41 | Stock Exchange Matching Engine | Match buy and sell orders using price-time priority.             |
| 42 | Limit Order Book               | Manage market and limit orders, partial fills and cancellations. |
| 43 | Market Data Distribution       | Stream real-time market and order-book updates.                  |
| 44 | Order Management System        | Manage the complete order lifecycle.                             |
| 45 | Execution Management System    | Control order execution and execution quality.                   |
| 46 | Algorithmic Trading Engine     | Run independently validated trading strategies.                  |
| 47 | Backtesting Engine             | Test strategies against historical market data.                  |
| 48 | Paper Trading Engine           | Execute strategies in a simulated trading environment.           |
| 49 | Transaction Cost Simulator     | Model commissions, slippage, spreads and market impact.          |
| 50 | Trade Reconciliation System    | Reconcile orders, executions, positions and balances.            |
| 79 | RL-Based Market Maker          | Learn and evaluate inventory-aware bid/ask quoting policies with execution costs and independent risk limits. |

## **7. Portfolio Management and Risk**

| ID | System                          | Primary functionality                                                  |
| -- | ------------------------------- | ---------------------------------------------------------------------- |
| 51 | Portfolio Management System     | Manage holdings, positions and allocations.                            |
| 52 | Portfolio Optimization Engine   | Construct diversified portfolios under defined constraints.            |
| 53 | Portfolio Exposure Intelligence | Identify geographical, sector, currency and asset exposure.            |
| 54 | Financial Risk Management       | Measure market, liquidity, concentration and counterparty risk.        |
| 55 | Systemic Risk Intelligence      | Identify interconnected financial vulnerabilities.                     |
| 56 | Capital and Margin Management   | Enforce leverage, capital and margin requirements.                     |
| 57 | Performance Attribution         | Identify sources of portfolio returns and losses.                      |
| 58 | Prop Firm Intelligence          | Analyse challenge rules, restrictions and simulated expected outcomes. |
| 59 | Automated Risk Enforcement      | Deterministic risk limits, trading circuit breakers and kill switches. |
| 80 | Deep Hedging for Options        | Train and evaluate neural hedging policies for option liabilities under transaction costs and declared risk objectives. |

## **8. Financial Research and Simulation Laboratory**

| ID | System                                 | Primary functionality                                           |
| -- | -------------------------------------- | --------------------------------------------------------------- |
| 60 | Financial Digital Twin                 | Simulate financial markets and interacting market participants. |
| 61 | Historical Market Replay               | Reconstruct historical market conditions.                       |
| 62 | Economic Scenario Simulator            | Simulate geopolitical and macroeconomic shocks.                 |
| 63 | Stress Testing Engine                  | Evaluate strategies and portfolios under extreme conditions.    |
| 64 | Monte Carlo Simulation                 | Model uncertain financial outcomes and risk distributions.      |
| 65 | Strategy Incubation System             | Evaluate strategies before controlled deployment.               |
| 66 | Prediction Accountability System       | Record forecasts and measure their subsequent accuracy.         |
| 67 | Model and Strategy Experimentation Lab | Conduct reproducible research and controlled experiments.       |

## **9. Shared Engineering Infrastructure**

| ID | System                          | Primary functionality                                                  |
| -- | ------------------------------- | ---------------------------------------------------------------------- |
| 68 | Financial Data Ingestion        | Collect structured and unstructured financial data.                    |
| 69 | Real-Time Event Processing      | Process continuous financial and global event streams.                 |
| 70 | Financial Data Lakehouse        | Store and process historical and real-time datasets.                   |
| 71 | Data Quality and Reconciliation | Validate accuracy, completeness, consistency and freshness.            |
| 72 | Point-in-Time Data Management   | Preserve historical information availability and prevent data leakage. |
| 73 | AI Model Serving                | Deploy, version and monitor machine learning models.                   |
| 74 | Multi-Agent Orchestration       | Coordinate specialized AI agents and enforce permissions.              |
| 75 | Security and Access Management  | Authentication, authorization, secrets and access controls.            |
| 76 | Audit and Governance            | Preserve decision trails, data lineage and research accountability.    |
| 77 | System Observability            | Metrics, logs, tracing, alerts and failure monitoring.                 |
| 78 | Intelligence Command Centre     | Unified interface for all integrated systems.                          |

## **10. Standalone AI Project Components**

These three user-added components must also be full independently usable industrial projects, each with its own public repository. Their product scope, potential applications and full-project release criteria are in [the standalone-project plan](docs/planning/standalone-ai-projects.md). All three have implementations; passing software gates and pending full-project acceptance are tracked separately in the registry.

| ID | System | Primary functionality |
| --- | --- | --- |
| 81 | Self-Improving AI Trading Agent | Discover, validate, optimise and adapt quantitative trading strategies. |
| 82 | Advanced RAG System | Retrieve, contextualise and verify knowledge across multiple data sources. |
| 83 | Autonomous Research AI System | Independently research, formulate hypotheses, conduct experiments and verify findings. |

## Professional platforms for inspiration

| Platform | Inspiration stated in the source |
| --- | --- |
| Bloomberg Terminal | Global financial and economic intelligence. |
| BlackRock Aladdin | Portfolio management, investment operations and risk. |
| Palantir Foundry | Knowledge graphs, data integration and decision intelligence. |
| QuantConnect | Quantitative research and algorithmic trading infrastructure. |
| LSEG Workspace | Market intelligence and institutional research. |

The Autonomous Quantitative Research Desk (33–40) is also inspired by the `ath-quant-desk` concept. Its repository or source URL has not been supplied.

These are inspiration references, not claims of feature parity, integrations, licenses, or verified technical architecture. The source image links are omitted because they do not define components or requirements.

## Additional source repositories

Added by the user on 2026-12-04. Repository landing pages were checked on that date. These extend the shared inspiration/research references; component IDs and completion status are unchanged. The suggested uses below guide future investigation, rather than claim compatibility or adopted design.

| Repository | Suggested use in this platform |
| --- | --- |
| [FinceptTerminal](https://github.com/Fincept-Corporation/FinceptTerminal) | Study financial-terminal workflows, market analytics and research interfaces, particularly for the Intelligence Command Centre (78). |
| [Machine Learning for Trading — Stefan Jansen](https://github.com/stefan-jansen/machine-learning-for-trading) | Study ML trading research, data/model evaluation and workflow examples; investigate relevance to the research desk (33–40), experimentation (67) and planned learned-policy components (79/80). |
| [Awesome Quant](https://github.com/wilsonfreitas/awesome-quant) | Discover quantitative-finance libraries and research resources for component-specific evaluation. |

These references are not runtime dependencies, verified integrations, performance endorsements or additional components. No source code was imported. Before reusing any code, data or assets, check the selected revision's license, attribution and data terms; the platform's MIT license does not replace upstream terms.

## Supplemental independently usable market-data applications

Added by user direction on 2026-12-05: eight standalone projects also serve as components of the combined platform. See [MDP-01 through MDP-08](docs/planning/standalone-market-data-projects.md) for names, purpose, related existing IDs, contracts and advanced-product gates. Their separate local repositories are siblings under YANTRIKA; original IDs 01–83 and responsibilities remain required and unchanged. This is additional application scope, not completion inferred from a PDF or eight replacements for canonical components.

## Four additional standalone quantitative products — 2026-12-05

QSP-01 Backtesting Engine from Scratch, QSP-02 Option Pricer, QSP-03 Robust Strategy and QSP-04 Risk Model are independent projects with separate neutral-name public repositories and reusable component boundaries. Their [full scopes and acceptance plans](docs/planning/standalone-quant-projects.md) and [machine registry](standalone-quant-projects.json) distinguish planned implementation from setup/publication. The eight MDP projects likewise retain independent ownership and neutral names; the [twelve-project catalog](STANDALONE_PROJECTS.md) is the canonical navigation entry point. Original IDs 01–83 remain unchanged; new project IDs supplement rather than renumber them.

## **11. Standalone Fintech Project Components — 84–95**

These twelve are full standalone products and reusable components, just like 81–83, with their own repos and [full acceptance plan](docs/planning/standalone-fintech-projects.md). Preserve MDP/QSP aliases for existing traces; they are not substitutes for primary scope membership.

| ID | Project/component | Alias | Required behavior |
| --- | --- | --- | --- |
| 84 | [10-K Risk-Language Detector](https://github.com/iamdpsingh/10k-risk-language-detector) | MDP-01 | Full standalone fintech project; versioned reusable component outputs |
| 85 | [Insider-Trade Watcher](https://github.com/iamdpsingh/insider-trade-watcher) | MDP-02 | Full standalone fintech project; versioned reusable component outputs |
| 86 | [Options Flow Scanner](https://github.com/iamdpsingh/options-flow-scanner) | MDP-03 | Full standalone fintech project; versioned reusable component outputs |
| 87 | [Crash Replay Stress-Tester](https://github.com/iamdpsingh/crash-replay-stress-tester) | MDP-04 | Full standalone fintech project; versioned reusable component outputs |
| 88 | [Earnings-Call Tone Tracker](https://github.com/iamdpsingh/earnings-call-tone-tracker) | MDP-05 | Full standalone fintech project; versioned reusable component outputs |
| 89 | [Sector Correlation Heatmap](https://github.com/iamdpsingh/sector-correlation-heatmap) | MDP-06 | Full standalone fintech project; versioned reusable component outputs |
| 90 | [Dividend Cashflow Forecaster](https://github.com/iamdpsingh/dividend-cashflow-forecaster) | MDP-07 | Full standalone fintech project; versioned reusable component outputs |
| 91 | [Order-Book Visualizer](https://github.com/iamdpsingh/order-book-visualizer) | MDP-08 | Full standalone fintech project; versioned reusable component outputs |
| 92 | [Backtesting Engine from Scratch](https://github.com/iamdpsingh/backtesting-engine-from-scratch) | QSP-01 | Full standalone fintech project; versioned reusable component outputs |
| 93 | [Option Pricer](https://github.com/iamdpsingh/option-pricer) | QSP-02 | Full standalone fintech project; versioned reusable component outputs |
| 94 | [Robust Strategy](https://github.com/iamdpsingh/robust-strategy) | QSP-03 | Full standalone fintech project; versioned reusable component outputs |
| 95 | [Risk Model](https://github.com/iamdpsingh/risk-model) | QSP-04 | Full standalone fintech project; versioned reusable component outputs |
