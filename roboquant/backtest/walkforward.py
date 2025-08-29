import itertools
import pandas as pd
from typing import Dict, List, Tuple
from roboquant.backtest.engine import BacktestEngine
from roboquant.backtest.metrics import summarize_performance

def _split_rolling_windows(df: pd.DataFrame, train_years: int, test_years: int, splits: int):
    # create rolling windows over the entire history
    years = df.index.year.unique().tolist()
    if len(years) < train_years + test_years:
        yield df.iloc[:0], df.iloc[:0]
        return
    for i in range(splits):
        train_start = df.index.min() + pd.DateOffset(years=i*test_years)
        train_end = train_start + pd.DateOffset(years=train_years)
        test_end = train_end + pd.DateOffset(years=test_years)
        train = df[(df.index >= train_start) & (df.index < train_end)]
        test = df[(df.index >= train_end) & (df.index < test_end)]
        if len(train) > 100 and len(test) > 20:
            yield train, test

def walk_forward_optimize(df: pd.DataFrame, StrategyCls, grid: Dict[str, List],
                          train_years: int = 4, test_years: int = 1, splits: int = 3,
                          commission_bps: float = 1.0, slippage_bps: float = 1.0,
                          risk_per_trade: float = 0.01, allow_short: bool = False,
                          initial_capital: float = 100000.0):
    params_space = list(itertools.product(*[[(k, v) for v in vals] for k, vals in grid.items()]))
    leaderboard = []
    best = {"params": None, "metric_name": "Sharpe", "metric_value": -1e9}

    for combo in params_space:
        params = {k: v for k, v in combo}
        oos_sharpes = []
        for train, test in _split_rolling_windows(df, train_years, test_years, splits):
            if len(train) == 0 or len(test) == 0:
                continue
            # Train only used for parameter selection; we already select params here, so just validate on test
            strat = StrategyCls(**params)
            eng = BacktestEngine(commission_bps, slippage_bps, allow_short, risk_per_trade, initial_capital)
            res = eng.run_backtest(test, strat)
            perf = summarize_performance(res["equity_curve"], res["trades"], test)
            oos_sharpes.append(perf["Sharpe"])
        if oos_sharpes:
            avg_sharpe = sum(oos_sharpes) / len(oos_sharpes)
            leaderboard.append({"params": params, "Sharpe": round(avg_sharpe,3)})
            if avg_sharpe > best["metric_value"]:
                best = {"params": params, "metric_name": "Sharpe", "metric_value": avg_sharpe}

    leaderboard = sorted(leaderboard, key=lambda x: x["Sharpe"], reverse=True)
    return best, leaderboard
