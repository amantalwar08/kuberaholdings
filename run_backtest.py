# Example: run an SMA crossover backtest on SPY
# Usage:
#   python examples/run_backtest.py
from roboquant.data.data_loader import load_data
from roboquant.strategy.sma_crossover import SMACrossover
from roboquant.backtest.engine import BacktestEngine
from roboquant.backtest.metrics import summarize_performance

data = load_data(["SPY"], start="2015-01-01", end=None, interval="1d")
df = data["SPY"]
strat = SMACrossover(fast=20, slow=100)
engine = BacktestEngine()
res = engine.run_backtest(df, strat)
perf = summarize_performance(res["equity_curve"], res["trades"], df)
print(perf)
