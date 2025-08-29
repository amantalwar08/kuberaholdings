from .broker_base import Broker

class PaperBroker(Broker):
    """Simple logger broker — records intended orders. Extend with a full fill simulator if desired."""
    def __init__(self, cash: float = 100000.0):
        self.cash = cash
        self.orders = []

    def market_order(self, symbol: str, qty: int, side: str):
        self.orders.append({"symbol": symbol, "qty": qty, "side": side})
        print(f"[PaperBroker] Market {side.upper()} {qty} {symbol}")
