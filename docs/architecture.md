# AI Market Regime & Strategy Research Console
### Architecture & Product Requirements Document — MVP through Phase 2
**Owner:** Soumya Pratik Sethi | **Type:** PM Portfolio Demo | **Scope:** NSE/BSE equities + Nifty/Bank Nifty options

---

## 1. Problem Statement

Retail and semi-professional traders (and the OP's own [existing trading-engine](#) built on Dhan API) make regime-blind decisions — the same strategy is applied in trending, ranging, and high-volatility markets, degrading performance when conditions shift. There is no accessible, explainable tool that (a) classifies the current market regime, (b) shows which strategies historically perform in that regime, and (c) explains *why* — most existing tools are either black-box (retail robo-signals) or require Bloomberg-terminal-tier budgets (institutional platforms).

## 2. Business Objective

**As a portfolio piece:** demonstrate the full PM lifecycle — problem framing, scoping under real constraints, technical trade-off reasoning, and a working (not mocked) demo — for an Associate PM interview loop. Signal: "can this person turn an unbounded, over-engineered stakeholder ask into something a team could actually ship."

**As a research tool:** give a working, explainable regime + strategy-performance view for NSE/BSE stocks and Nifty/Bank Nifty options that can eventually feed the existing [[trading-engine]].

**Explicitly out of scope for this document:** the original 20-module/9-asset-class/full-broker-integration spec. That belongs in an "institutional platform" pitch deck, not a build plan — see §11.

## 3. Scope Decision (why this cut)

| Cut from original spec | Why |
|---|---|
| 9 asset classes → 2 (NSE/BSE equities, Nifty/Bank Nifty options) | You already have live data access + domain knowledge here via trading-engine; every other market is a cold start |
| 20 microservices → 1 modular monolith | No traffic/team justifies service-boundary overhead yet; monolith with clean internal module boundaries can split later without a rewrite |
| LSTM/Transformer regime ensemble → HMM + GMM only for MVP | Simpler models are auditable and explainable in an interview; add deep models only if they beat the baseline on held-out data (prevents hallucination-prone "AI theater") |
| Genetic-algorithm strategy generator → rule-grid search (bounded combinations) for MVP | GA needs a validated fitness function first; searching a bounded rule-grid gets you a real leaderboard without the overfitting risk of unconstrained evolution |
| Live broker integration, real/paper order execution → deferred to Phase 2 | Not needed to prove the PM/architecture story; adds compliance and cost surface for no portfolio value yet |
| Kafka, Kubernetes, Terraform, Prometheus/Grafana → deferred | Justified only once there's a real scaling bottleneck; premature for a single-user demo |

## 4. MVP Functional Requirements (buildable in a few focused weekends)

| ID | Requirement |
|---|---|
| FR-1 | Ingest daily OHLCV for a configurable NSE/BSE stock/index list (start: Nifty 50 constituents + Nifty/Bank Nifty index) |
| FR-2 | Compute a core indicator set: EMA, SMA, RSI, ATR, ADX, Bollinger Bands, realized volatility, rolling Sharpe |
| FR-3 | Classify each day into a market regime (Bull / Bear / Sideways / High-Vol / Low-Vol) via HMM + GMM ensemble vote |
| FR-4 | Run a bounded rule-grid strategy search (EMA cross × RSI threshold × ADX filter combinations, ~500–2,000 rules) per regime, backtest each on historical data |
| FR-5 | Rank strategies by regime-conditional Sharpe/Sortino/max-drawdown; expose a leaderboard |
| FR-6 | For the current regime, show top-3 strategies with plain-language + SHAP-based explanation of the regime call and strategy fit |
| FR-7 | Dashboard: regime timeline, equity curve for selected strategy, drawdown chart, strategy leaderboard, feature-importance panel |

## 5. Phase 2 Functional Requirements (3+ month extension, only after MVP validates)

| ID | Requirement |
|---|---|
| FR-8 | Walk-forward validation harness (replaces single historical backtest as the ranking basis) |
| FR-9 | Paper trading loop against live/delayed NSE data, no real orders |
| FR-10 | Genetic-algorithm mutation loop seeded from the Phase-1 rule-grid winners |
| FR-11 | Portfolio-level view: correlation heatmap + basic mean-variance allocation across top strategies |
| FR-12 | Extend regime engine with an LSTM model, A/B'd against the HMM/GMM baseline before promotion |
| FR-13 | Feed validated signals into [[trading-engine]]'s existing Dhan-API execution layer (manual approval gate, not auto-execution) |

## 6. Non-Functional Requirements

- **Explainability:** every regime call and strategy ranking must surface a feature-importance / SHAP explanation — no unexplained "black box says buy"
- **Backtest integrity:** all backtests include transaction cost + slippage assumptions (even simplified flat-bps models); no zero-cost backtests, since that's the single most common source of misleading strategy rankings
- **Reproducibility:** every backtest run is versioned (data snapshot + rule set + code commit) so a leaderboard entry can be re-run and verified
- **Latency:** MVP is daily-bar batch, not real-time — no latency SLA needed yet
- **Cost ceiling:** MVP must run on existing EC2 instance + free/low-cost data source (NSE historical data via yfinance/nsepy-style sources, or your existing Dhan API access) — no new paid data subscriptions for the demo

## 7. User Flow (MVP)

1. User selects instrument universe (e.g., Nifty 50 + Bank Nifty) and date range → triggers data ingest + indicator computation
2. System classifies historical regimes and displays the regime timeline
3. Rule-grid search runs (async job), backtests each rule against each regime segment
4. Leaderboard populates, ranked by regime-conditional risk-adjusted return
5. User selects a strategy → sees equity curve, drawdown, and an explanation panel ("Ranked #1 in High-Volatility regime because RSI>65 + ADX>25 combination captured 6 of 7 momentum bursts in this segment, Sharpe 1.8 vs universe avg 0.6")
6. User checks "current regime" panel → sees today's classification + top-3 recommended strategies for that regime

## 8. System Architecture (MVP — modular monolith)

```
                        ┌─────────────────────────┐
                        │   React + Recharts UI    │
                        │  (dashboard, leaderboard) │
                        └────────────┬─────────────┘
                                     │ REST (FastAPI)
                        ┌────────────▼─────────────┐
                        │        API Layer          │
                        │  (auth-free for demo;      │
                        │   single-user)             │
                        └────────────┬─────────────┘
          ┌──────────────┬───────────┼───────────┬──────────────┐
          ▼              ▼           ▼           ▼              ▼
   ┌────────────┐ ┌────────────┐ ┌────────┐ ┌──────────┐ ┌────────────┐
   │ Data Ingest │ │  Feature   │ │ Regime │ │ Strategy │ │ Backtest & │
   │  Module     │ │ Engineering│ │ Engine │ │  Search  │ │  Ranking   │
   │(yfinance/   │ │  Module    │ │(HMM+   │ │  Module  │ │  Module    │
   │ Dhan API)   │ │            │ │ GMM)   │ │          │ │            │
   └──────┬──────┘ └─────┬──────┘ └───┬────┘ └────┬─────┘ └─────┬──────┘
          └──────────────┴────────────┴───────────┴──────────────┘
                                     │
                        ┌────────────▼─────────────┐
                        │  PostgreSQL + TimescaleDB  │
                        │  (single instance)         │
                        └────────────────────────────┘
```

Celery + Redis handle the async rule-grid backtest job so the API stays responsive. No Kafka — a scheduled/triggered batch job is sufficient at this data volume.

**When to split into services (not now):** if you add multiple concurrent users, live streaming data, or need independent scaling of the backtest workload — none of which apply to a portfolio demo.

## 9. Database Design (core tables)

```sql
-- Price data (TimescaleDB hypertable)
CREATE TABLE ohlcv (
    symbol TEXT NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    open NUMERIC, high NUMERIC, low NUMERIC, close NUMERIC, volume BIGINT,
    PRIMARY KEY (symbol, ts)
);

-- Computed indicators, wide table per symbol/date
CREATE TABLE features (
    symbol TEXT NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    ema_20 NUMERIC, ema_50 NUMERIC, rsi_14 NUMERIC, atr_14 NUMERIC,
    adx_14 NUMERIC, bb_upper NUMERIC, bb_lower NUMERIC,
    realized_vol_20d NUMERIC, rolling_sharpe_60d NUMERIC,
    PRIMARY KEY (symbol, ts)
);

-- Regime classification per symbol/date
CREATE TABLE regime_labels (
    symbol TEXT NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    regime TEXT NOT NULL, -- bull, bear, sideways, high_vol, low_vol
    hmm_confidence NUMERIC, gmm_confidence NUMERIC, ensemble_confidence NUMERIC,
    PRIMARY KEY (symbol, ts)
);

-- Generated strategy rules
CREATE TABLE strategies (
    id UUID PRIMARY KEY,
    rule_definition JSONB NOT NULL, -- entry/exit conditions
    strategy_type TEXT NOT NULL, -- momentum, mean_reversion, breakout
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Backtest results, one row per strategy x symbol x regime segment
CREATE TABLE backtest_results (
    id UUID PRIMARY KEY,
    strategy_id UUID REFERENCES strategies(id),
    symbol TEXT NOT NULL,
    regime TEXT,
    sharpe NUMERIC, sortino NUMERIC, max_drawdown NUMERIC,
    total_return NUMERIC, win_rate NUMERIC, trade_count INT,
    data_snapshot_id TEXT NOT NULL, -- reproducibility
    run_at TIMESTAMPTZ DEFAULT now()
);
```

## 10. API Design (MVP endpoints)

```
POST   /ingest/run              { symbols[], start_date, end_date }
GET    /regime/current           { symbol } -> current regime + confidence + explanation
GET    /regime/timeline          { symbol, start, end } -> daily regime history
POST   /strategies/search/run    { symbols[], regime_filter? } -> triggers async rule-grid job
GET    /strategies/leaderboard   { symbol?, regime? } -> ranked results
GET    /strategies/{id}/explain  -> feature importance + SHAP summary
GET    /backtest/{id}/equity-curve
```

## 11. Security, Deployment, Testing, Monitoring (right-sized for a demo)

- **Security:** single-user demo — no auth needed for MVP; if shared publicly, add basic API-key gate. No real money movement anywhere, so brokerage-grade security controls are explicitly not required at this stage.
- **Deployment:** Docker Compose on your existing EC2 instance; one `docker-compose up` for API + Postgres + Redis + Celery worker. GitHub Actions for lint/test on push — full CI/CD pipeline is overkill for a single-user demo.
- **Testing:** unit tests for indicator math (known-value fixtures), regime classifier (synthetic regime-labeled series), and backtest engine (hand-computed expected P&L on a toy dataset) — this is the highest-leverage testing investment, since silent bugs in backtest math are what produce believable-but-wrong strategy rankings.
- **Monitoring:** none needed for MVP beyond application logs; revisit if this becomes a always-on service.

## 12. Effort Estimate & Roadmap

| Sprint | Weeks | Deliverable |
|---|---|---|
| 1 (weekend) | Data ingest + feature engineering module, DB schema live | Indicators computing correctly for Nifty 50 |
| 2 (weekend) | HMM + GMM regime engine | Regime timeline visibly matches known historical bull/bear periods (sanity check against 2020 crash, 2021 rally) |
| 3 (weekend) | Rule-grid generator + backtest engine | Leaderboard populated, reproducible runs |
| 4 (weekend) | Dashboard (React) + explanation panel | End-to-end demo walkthrough works |
| Phase 2, months 2–4 | Walk-forward validation, paper trading, GA mutation loop, portfolio view | Extends MVP without a rewrite |

**Total MVP effort: ~4 focused weekends** (matches your stated budget). Phase 2 fits the 3-month part-time budget.

## 13. Key Risks & Assumptions

- **Assumption:** free/existing data sources (yfinance, Dhan API historical) have sufficient NSE/BSE coverage and history depth — needs a quick spike to confirm before Sprint 1
- **Risk:** regime classification on daily bars for Indian equities may be noisier than US equities due to lower liquidity in mid/small caps — mitigate by starting with Nifty 50 + index-level data only
- **Risk:** rule-grid backtests are still prone to in-sample overfitting even without a full GA — mitigate with a strict train/test date split from day one, and report out-of-sample metrics only on the leaderboard
- **Explicit non-goal:** this system is not, and should not be marketed as, a system that reliably predicts profitable trades. The portfolio value is in the explainability and engineering discipline, not in a claim of alpha generation.

## 14. Explicit Note on the Original Full-Spec Ask

The original 20-module institutional platform remains documented conceptually (regime engine → strategy generator → GA optimizer → multi-engine backtesting → paper trading → portfolio optimization → risk engine → explainable AI → dashboard, across 9 asset classes and 5 brokers) as a **future-state target architecture** worth referencing in interviews to show systems-thinking range — but it is not the build plan. If asked "could this scale to that," the honest answer: yes, by incrementally extracting the monolith's modules into services as usage/data volume actually demands it (regime engine and backtest engine would be the first two split out, since they're the most compute-heavy), not by building all 20 services up front.
