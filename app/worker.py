"""Celery app for the async rule-grid backtest job (docs/architecture.md §8)."""
import os
from celery import Celery

celery_app = Celery(
    "quant_regime_console",
    broker=os.environ.get("CELERY_BROKER_URL", "redis://redis:6379/0"),
    backend=os.environ.get("CELERY_RESULT_BACKEND", "redis://redis:6379/0"),
)

celery_app.conf.task_routes = {"app.strategy.tasks.*": {"queue": "backtest"}}

# Sprint 3: add app.strategy.tasks.run_grid_search as a Celery task,
# invoked from POST /strategies/search/run instead of running synchronously.
