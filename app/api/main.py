"""FastAPI entrypoint. Endpoints match docs/architecture.md §10.

Routes are stubbed with clear NotImplementedError markers pointing to the sprint
that implements them — intentional, so `docker compose up` runs and /docs renders
from Sprint 1 onward even before every module is built out.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from app.strategy.tasks import run_grid_search as run_grid_search_task

app = FastAPI(
    title="AI Market Regime & Strategy Research Console",
    description="Explainable regime detection + strategy backtesting for NSE/BSE and Nifty/Bank Nifty options.",
    version="0.1.0",
)


class IngestRequest(BaseModel):
    symbols: List[str]
    start_date: str
    end_date: str


class StrategySearchRequest(BaseModel):
    symbols: List[str]
    regime_filter: Optional[str] = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest/run")
def ingest_run(req: IngestRequest):
    """Sprint 1. See app/ingestion/ingest.py."""
    raise HTTPException(status_code=501, detail="Sprint 1: wire app.ingestion.ingest.fetch_ohlcv")


@app.get("/regime/current")
def regime_current(symbol: str):
    """Sprint 2. See app/regime/classify.py."""
    raise HTTPException(status_code=501, detail="Sprint 2: wire regime classifier + label mapping")


@app.get("/regime/timeline")
def regime_timeline(symbol: str, start: str, end: str):
    """Sprint 2."""
    raise HTTPException(status_code=501, detail="Sprint 2: wire regime classifier + label mapping")


@app.post("/strategies/search/run")
def strategy_search_run(req: StrategySearchRequest):
    """Sprint 3. Should enqueue a Celery job, not run synchronously — grid search
    across the momentum + mean-reversion grids will take longer than an HTTP timeout.
    """
    task = run_grid_search_task.delay(
        symbols=req.symbols, regime_filter=req.regime_filter
    )
    return {"task_id": task.id, "status": "queued"}


@app.get("/strategies/leaderboard")
def strategies_leaderboard(symbol: Optional[str] = None, regime: Optional[str] = None):
    """Sprint 3."""
    raise HTTPException(status_code=501, detail="Sprint 3: query backtest_results, rank_results()")


@app.get("/strategies/{strategy_id}/explain")
def strategy_explain(strategy_id: str):
    """Sprint 4. SHAP-based explanation — see docs/architecture.md FR-6."""
    raise HTTPException(status_code=501, detail="Sprint 4: SHAP explanation panel")


@app.get("/backtest/{backtest_id}/equity-curve")
def backtest_equity_curve(backtest_id: str):
    """Sprint 4."""
    raise HTTPException(status_code=501, detail="Sprint 4: equity curve for dashboard")
