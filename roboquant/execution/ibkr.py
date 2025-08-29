import os
try:
    from ib_insync import IB, Stock, MarketOrder
except Exception as e:
    IB = None

from .broker_base import Broker

class IBKRBroker(Broker):
    def __init__(self, host: str=None, port: int=None, client_id: int=None):
        if IB is None:
            raise ImportError("ib_insync not installed. pip install ib-insync")
        host = host or os.environ.get("IBKR_HOST", "127.0.0.1")
        port = int(port or os.environ.get("IBKR_PORT", "7497"))  # 7497 paper, 7496 live
        client_id = int(client_id or os.environ.get("IBKR_CLIENT_ID", "111"))
        self.ib = IB()
        self.ib.connect(host, port, clientId=client_id)

    def market_order(self, symbol: str, qty: int, side: str):
        contract = Stock(symbol, "SMART", "USD")
        action = "BUY" if side == "buy" else "SELL"
        order = MarketOrder(action, qty)
        trade = self.ib.placeOrder(contract, order)
        print(f"[IBKR] Submitted market {action} {qty} {symbol}")
