"""Celery tasks for the strategy backtesting module.

The main grid-search task is run asynchronously to avoid blocking the API,
as it can take a significant amount of time to complete.

See docs/architecture.md §8.
"""
from typing import List, Optional

from app.backtest.run import run_momentum_backtest
from app.features.compute import add_core_indicators
from app.ingestion.ingest import fetch_ohlcv
from app.strategy.generate import (
    generate_mean_reversion_grid,
    generate_momentum_grid,
)
from app.worker import celery_app


@celery_app.task(name="strategy.run_grid_search")
def run_grid_search(symbols: List[str], regime_filter: Optional[str] = None):
    """
    Main grid search task.

    This task:
    1. Generates strategy rule grids (momentum, mean-reversion).
    2. Fetches data for the given symbols.
    3. Computes features on that data.
    4. For each rule, runs the backtest.
    5. Persists the results to the `backtest_results` table.
    """
    print(
        f"Starting async grid search for symbols: {symbols}, regime: {regime_filter or 'all'}"
    )

    # 1. Generate rules
    momentum_rules = generate_momentum_grid()
    mean_reversion_rules = generate_mean_reversion_grid()
    all_rules = momentum_rules + mean_reversion_rules
    print(f"Generated {len(all_rules)} total strategies to test.")

    # 2. Fetch and prepare data (using the first symbol for now)
    # TODO: Handle multi-symbol backtesting properly.
    symbol = symbols[0]
    print(f"Fetching data for {symbol}...")
    price_df = fetch_ohlcv([symbol], "2020-01-01", "2023-12-31")
    features_df = add_core_indicators(price_df.copy())
    print("Feature computation complete.")

    # 3. Run backtests
    results = []
    for i, rule in enumerate(all_rules):
        # NOTE: Only momentum backtest is implemented. Skipping others.
        if rule.strategy_type == "momentum":
            print(f"  ({i+1}/{len(all_rules)}) Backtesting momentum rule...")
            stats = run_momentum_backtest(price_df, features_df, rule)
            results.append({"rule": rule, "stats": stats})
            annual_return = stats.get("Annualized Return [%]", stats.get("Annual Return"))
            sharpe = stats.get("Sharpe Ratio")
            ar_str = f"{annual_return / 100:.2%}" if annual_return is not None else "N/A"
            sh_str = f"{float(sharpe):.2f}" if sharpe is not None else "N/A"
            print(f"    -> Annual Return: {ar_str}, Sharpe Ratio: {sh_str}")
        else:
            print(f"  ({i+1}/{len(all_rules)}) Skipping '{rule.strategy_type}' rule (backtest not implemented).")


    print("Grid search finished.")
    # TODO: Persist results to database.

    return {
        "status": "complete",
        "message": f"Grid search complete. Tested {len(results)} strategies.",
    }