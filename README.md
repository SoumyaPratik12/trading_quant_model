# AI Market Regime & Strategy Research Console

Explainable market-regime detection and strategy backtesting for NSE/BSE equities and Nifty/Bank Nifty options.

Built as a scoped, working demo — not the full institutional-platform spec. See [`docs/architecture.md`](docs/architecture.md) for the full PRD, scope decisions, and the future-state roadmap.

## Why this exists

Most retail strategies are regime-blind — the same rules run in a trending market and a choppy one. This console:
1. Classifies the current market regime (Bull / Bear / Sideways / High-Vol / Low-Vol) via an HMM + GMM ensemble
2. Backtests a bounded grid of rule-based strategies per regime
3. Surfaces a ranked leaderboard with an explanation for *why* each strategy fits its regime (feature importance, not a black box)

## Status

MVP in progress. See `docs/architecture.md` §12 for the sprint plan.

## Stack

FastAPI · PostgreSQL · Celery + Redis · hmmlearn · vectorbt · React + Recharts · Docker Compose

Full stack rationale and alternatives considered: `docs/architecture.md`.

## Quickstart

```bash
cp .env.example .env
docker compose up --build
# API: http://localhost:8000/docs
```

Run everything via Docker Compose only (API, Celery worker, Postgres, Redis). Do not start `uvicorn` or `celery` on the host.

## Repo layout

```
app/
  ingestion/    # OHLCV data pull (yfinance / Dhan API)
  features/     # indicator computation (EMA, RSI, ATR, ADX, Bollinger, vol, Sharpe)
  regime/       # HMM + GMM regime classifier
  strategy/     # rule-grid generator + vectorbt backtest runner
  backtest/     # ranking, leaderboard, SHAP explanations
  api/          # FastAPI routers
docs/
  architecture.md   # full PRD: requirements, DB schema, API design, roadmap
tests/
scripts/         # one-off setup / data-load scripts
```

## Non-goals

This is not a signal generator claiming reliable alpha, and it does not place real or paper trades in the MVP. See `docs/architecture.md` §13.
