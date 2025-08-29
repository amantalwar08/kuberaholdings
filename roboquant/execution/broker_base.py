from abc import ABC, abstractmethod

class Broker(ABC):
    @abstractmethod
    def market_order(self, symbol: str, qty: int, side: str):
        """Place a market order. side in {'buy','sell'}"""
        pass
