import pandas as pd
from .base import Strategy
from roboquant.indicators import atr

class VolatilityBreakout(Strategy):
    def __init__(self, lookback: int = 20, atr_period: int = 14, atr_mult: float = 1.5):
        self.lookback = lookback
        self.atr_period = atr_period
        self.atr_mult = atr_mult

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["hh"] = out["high"].rolling(self.lookback, min_periods=self.lookback).max()
        out["ll"] = out["low"].rolling(self.lookback, min_periods=self.lookback).min()
        out["signal"] = 0
        out.loc[out["close"] > out["hh"].shift(1), "signal"] = 1
        out.loc[out["close"] < out["ll"].shift(1), "signal"] = -1
        out["atr"] = atr(out["high"], out["low"], out["close"], self.atr_period)
        return out[["signal","atr"]]
