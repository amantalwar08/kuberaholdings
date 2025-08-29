# Example: submit live paper orders with Alpaca (set env keys first)
# Usage:
#   python examples/run_live.py
import os
from roboquant.data.data_loader import load_data
from roboquant.strategy.sma_crossover import SMACrossover
from roboquant.backtest.engine import BacktestEngine
from roboquant.execution.alpaca import AlpacaBroker

symbols = ["SPY"]
data = load_data(symbols, start="2023-01-01", end=None, interval="1d")
strat = SMACrossover(fast=20, slow=100)
engine = BacktestEngine(initial_capital=100000, risk_per_trade=0.01)
broker = AlpacaBroker()

for sym, df in data.items():
    sig, qty = engine.decide_live_order(df, strat, capital=100000)
    if sig != 0 and qty > 0:
        side = "buy" if sig > 0 else "sell"
        broker.market_order(sym, qty, side)
    else:
        print(f"{sym}: no trade")
