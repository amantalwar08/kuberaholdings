import pandas as pd
from .base import Strategy
from roboquant.indicators import rsi, atr

class RSIMeanReversion(Strategy):
    def __init__(self, lower: int = 30, upper: int = 70, exit_long: int = 50, exit_short: int = 50, atr_period: int = 14, atr_mult: float = 2.0):
        self.lower = lower
        self.upper = upper
        self.exit_long = exit_long
        self.exit_short = exit_short
        self.atr_period = atr_period
        self.atr_mult = atr_mult

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["rsi"] = rsi(out["close"], 14)
        out["signal"] = 0
        # Entries
        out.loc[out["rsi"] < self.lower, "signal"] = 1
        out.loc[out["rsi"] > self.upper, "signal"] = -1
        # Exits to flat (oversold/overbought mean‑reversion exit thresholds)
        out.loc[out["rsi"] > self.exit_long, "signal"] = out["signal"].where(out["signal"] != 1, 0)
        out.loc[out["rsi"] < self.exit_short, "signal"] = out["signal"].where(out["signal"] != -1, 0)
        # ATR for stops
        from roboquant.indicators import atr
        out["atr"] = atr(out["high"], out["low"], out["close"], self.atr_period)
        return out[["signal","atr"]]
