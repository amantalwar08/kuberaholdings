import pandas as pd
from .base import Strategy
from roboquant.indicators import sma, atr

class SMACrossover(Strategy):
    def __init__(self, fast: int = 20, slow: int = 100, atr_period: int = 14, atr_mult: float = 2.0):
        if fast >= slow:
            raise ValueError("fast must be < slow")
        self.fast = fast
        self.slow = slow
        self.atr_period = atr_period
        self.atr_mult = atr_mult

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["fast"] = sma(out["close"], self.fast)
        out["slow"] = sma(out["close"], self.slow)
        out["signal"] = 0
        out.loc[out["fast"] > out["slow"], "signal"] = 1
        out.loc[out["fast"] < out["slow"], "signal"] = -1
        # Risk: stop at ATR*mult from entry
        out["atr"] = atr(out["high"], out["low"], out["close"], self.atr_period)
        return out[["signal","atr"]]
