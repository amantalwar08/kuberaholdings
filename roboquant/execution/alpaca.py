import os
try:
    import alpaca_trade_api as tradeapi
except Exception as e:
    tradeapi = None

from .broker_base import Broker

class AlpacaBroker(Broker):
    def __init__(self):
        if tradeapi is None:
            raise ImportError("alpaca_trade_api not installed. pip install alpaca-trade-api")
        key = os.environ.get("ALPACA_API_KEY_ID")
        secret = os.environ.get("ALPACA_API_SECRET_KEY")
        base_url = os.environ.get("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")
        if not key or not secret:
            raise ValueError("Set ALPACA_API_KEY_ID and ALPACA_API_SECRET_KEY environment variables.")
        self.api = tradeapi.REST(key, secret, base_url=base_url, api_version="v2")

    def market_order(self, symbol: str, qty: int, side: str):
        # Time-in-force DAY and market order; production users may prefer MOO/LOO or VWAP/TWAP algos
        self.api.submit_order(symbol=symbol, qty=qty, side=side, type="market", time_in_force="day")
        print(f"[Alpaca] Submitted market {side.upper()} {qty} {symbol}")
