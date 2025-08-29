import numpy as np
import pandas as pd
from typing import List

def _returns_from_equity(equity_curve: pd.DataFrame):
    ec = equity_curve["equity"].ffill()
    rets = ec.pct_change().dropna()
    return rets

def cagr(equity_curve: pd.DataFrame, periods_per_year: int = 252):
    ec = equity_curve["equity"].dropna()
    if len(ec) < 2:
        return 0.0
    total_return = ec.iloc[-1] / ec.iloc[0] - 1.0
    years = len(ec) / periods_per_year
    if years <= 0:
        return 0.0
    return (1 + total_return) ** (1 / years) - 1

def sharpe(equity_curve: pd.DataFrame, rf: float = 0.0, periods_per_year: int = 252):
    rets = _returns_from_equity(equity_curve)
    if rets.std() == 0 or len(rets) == 0:
        return 0.0
    excess = rets - rf / periods_per_year
    return np.sqrt(periods_per_year) * excess.mean() / excess.std()

def sortino(equity_curve: pd.DataFrame, rf: float = 0.0, periods_per_year: int = 252):
    rets = _returns_from_equity(equity_curve)
    downside = rets[rets < 0.0]
    dd = downside.std()
    if dd == 0 or len(rets) == 0:
        return 0.0
    excess = rets - rf / periods_per_year
    return np.sqrt(periods_per_year) * excess.mean() / dd

def max_drawdown(equity_curve: pd.DataFrame):
    ec = equity_curve["equity"].ffill()
    roll_max = ec.cummax()
    drawdown = ec / roll_max - 1.0
    return drawdown.min()

def win_rate(trades: List):
    if not trades:
        return 0.0
    wins = sum(1 for t in trades if t.pnl > 0)
    return wins / len(trades)

def summarize_performance(equity_curve: pd.DataFrame, trades: List, price_df: pd.DataFrame):
    return {
        "CAGR": round(float(cagr(equity_curve)), 4),
        "Sharpe": round(float(sharpe(equity_curve)), 3),
        "Sortino": round(float(sortino(equity_curve)), 3),
        "MaxDrawdown": round(float(max_drawdown(equity_curve)), 4),
        "WinRate": round(float(win_rate(trades)), 3),
        "NumTrades": int(len(trades)),
        "FinalEquity": round(float(equity_curve["equity"].ffill().iloc[-1]), 2),
        "StartEquity": round(float(equity_curve["equity"].ffill().iloc[0]), 2),
    }
