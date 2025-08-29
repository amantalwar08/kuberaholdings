import itertools
from typing import Dict, List, Tuple
from roboquant.backtest.engine import BacktestEngine
from roboquant.backtest.metrics import summarize_performance

def grid_search_params(df, StrategyCls, grid: Dict[str, List],
                       commission_bps: float = 1.0, slippage_bps: float = 1.0,
                       risk_per_trade: float = 0.01, allow_short: bool = False,
                       initial_capital: float = 100000.0):
    params_space = list(itertools.product(*[[(k, v) for v in vals] for k, vals in grid.items()]))
    leaderboard = []
    best = {"params": None, "metric_name": "Sharpe", "metric_value": -1e9}
    for combo in params_space:
        params = {k: v for k, v in combo}
        strat = StrategyCls(**params)
        eng = BacktestEngine(commission_bps, slippage_bps, allow_short, risk_per_trade, initial_capital)
        res = eng.run_backtest(df, strat)
        perf = summarize_performance(res["equity_curve"], res["trades"], df)
        leaderboard.append({"params": params, **perf})
        if perf["Sharpe"] > best["metric_value"]:
            best = {"params": params, "metric_name": "Sharpe", "metric_value": perf["Sharpe"]}
    leaderboard = sorted(leaderboard, key=lambda x: x["Sharpe"], reverse=True)
    return best, leaderboard
