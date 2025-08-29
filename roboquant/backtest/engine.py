from dataclasses import dataclass
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from roboquant.utils.logger import get_logger

logger = get_logger()

@dataclass
class Trade:
    entry_dt: pd.Timestamp
    exit_dt: pd.Timestamp
    side: int  # +1 long, -1 short
    entry_price: float
    exit_price: float
    qty: int
    pnl: float

class BacktestEngine:
    def __init__(self, commission_bps: float = 1.0, slippage_bps: float = 1.0,
                 allow_short: bool = False, risk_per_trade: float = 0.01,
                 initial_capital: float = 100000.0):
        self.commission_bps = commission_bps
        self.slippage_bps = slippage_bps
        self.allow_short = allow_short
        self.risk_per_trade = risk_per_trade
        self.initial_capital = initial_capital

    def _next_open_prices(self, df: pd.DataFrame) -> pd.Series:
        return df["open"].shift(-1)

    def _apply_costs(self, price: float) -> float:
        # Apply half‑spread slippage + commission to execution price
        total_bps = (self.slippage_bps + self.commission_bps) / 10000.0
        return price * (1 + total_bps)

    def _apply_costs_sell(self, price: float) -> float:
        total_bps = (self.slippage_bps + self.commission_bps) / 10000.0
        return price * (1 - total_bps)

    def _size_position(self, capital: float, entry_price: float, atr: float) -> int:
        # Risk‑based sizing: risk_per_trade of capital with stop at 2*ATR (approx). If ATR missing, fall back to 10% equity
        if np.isnan(atr) or atr <= 0:
            qty = int(capital * 0.1 / entry_price)
            return max(qty, 0)
        stop_dist = 2.0 * atr
        risk_dollars = capital * self.risk_per_trade
        qty = int(risk_dollars / stop_dist)
        return max(qty, 0)

    def run_backtest(self, df: pd.DataFrame, strategy) -> Dict:
        data = df.copy()
        signals = strategy.generate_signals(data)
        data = data.join(signals, how="left")
        data["signal"] = data["signal"].fillna(0).astype(int)
        # Use next‑bar open for fills
        next_open = self._next_open_prices(data)

        cash = self.initial_capital
        qty = 0
        side = 0
        entry_price = np.nan
        entry_dt = None
        trades: List[Trade] = []
        equity_curve = []

        for i in range(len(data)-1):  # last row cannot execute next‑bar
            row = data.iloc[i]
            dt = data.index[i]
            sig = int(row["signal"])
            atr_val = row.get("atr", np.nan)

            # Signal interpretation: target position side (-1,0,1)
            target_side = sig
            if target_side not in (-1, 0, 1):
                target_side = 0
            if target_side == -1 and not self.allow_short:
                target_side = 0

            # If current side != target, exit then maybe enter
            if side != 0 and side != target_side:
                # exit at next open
                exit_px = next_open.iloc[i]
                if side == 1:
                    exit_px = self._apply_costs_sell(exit_px)
                    cash += qty * exit_px
                elif side == -1:
                    exit_px = self._apply_costs(exit_px)
                    cash -= qty * exit_px
                pnl = (exit_px - entry_price) * qty * side
                trades.append(Trade(entry_dt, data.index[i+1], side, entry_price, exit_px, qty, pnl))
                qty = 0
                side = 0
                entry_price = np.nan

            # Enter if target_side != 0 and currently flat
            if target_side != 0 and side == 0:
                entry_px = next_open.iloc[i]
                entry_px_cost = self._apply_costs(entry_px) if target_side == 1 else self._apply_costs_sell(entry_px)
                size = self._size_position(cash, entry_px_cost, atr_val)
                if size > 0:
                    if target_side == 1:
                        # buy
                        cost = size * entry_px_cost
                        if cost <= cash:
                            cash -= cost
                            qty = size
                            side = 1
                            entry_price = entry_px_cost
                            entry_dt = data.index[i+1]
                    else:
                        # short: borrow shares, receive proceeds
                        proceeds = size * entry_px_cost
                        cash += proceeds
                        qty = size
                        side = -1
                        entry_price = entry_px_cost
                        entry_dt = data.index[i+1]

            # Track equity assuming mark‑to‑market on close
            mtm_price = data["close"].iloc[i]
            pos_value = qty * (mtm_price if side == 1 else -mtm_price) * side if side != 0 else 0.0
            equity = cash + (qty * mtm_price * side if side != 0 else 0.0)
            equity_curve.append((dt, equity))

        # Close any open position at final next open if possible
        if side != 0 and len(data) >= 2:
            last_idx = len(data) - 2
            exit_px = self._next_open_prices(data).iloc[last_idx]
            if side == 1:
                exit_px = self._apply_costs_sell(exit_px)
                cash += qty * exit_px
            else:
                exit_px = self._apply_costs(exit_px)
                cash -= qty * exit_px
            pnl = (exit_px - entry_price) * qty * side
            trades.append(Trade(entry_dt, data.index[-1], side, entry_price, exit_px, qty, pnl))
            qty = 0
            side = 0

        ec = pd.DataFrame(equity_curve, columns=["datetime","equity"]).set_index("datetime")
        return {"equity_curve": ec, "trades": trades}

    def decide_live_order(self, df: pd.DataFrame, strategy, capital: float):
        """Return tuple (signal, qty) for most recent completed bar's signal."""
        if len(df) < 50:
            return 0, 0
        sigs = strategy.generate_signals(df)
        sig = int(sigs["signal"].iloc[-2])  # use last completed
        atr_val = sigs.get("atr", np.nan).iloc[-2] if "atr" in sigs.columns else np.nan
        if sig == 0:
            return 0, 0
        last_price = df["close"].iloc[-1]
        qty = self._size_position(capital, last_price, atr_val)
        return sig, qty
