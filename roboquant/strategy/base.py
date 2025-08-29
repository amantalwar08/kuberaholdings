from abc import ABC, abstractmethod
import pandas as pd

class Strategy(ABC):
    """
    Implement generate_signals(df) -> DataFrame with required columns:
      - signal: -1 short, 0 flat, +1 long
      Optional columns:
      - stop_loss: price level for stop
      - take_profit: price level for TP
    """
    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        pass
