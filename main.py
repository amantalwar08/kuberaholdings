import argparse
import json
import os
import pandas as pd
from roboquant.data.data_loader import load_data
from roboquant.strategy.sma_crossover import SMACrossover
from roboquant.strategy.rsi_mean_reversion import RSIMeanReversion
from roboquant.strategy.volatility_breakout import VolatilityBreakout
from roboquant.backtest.engine import BacktestEngine
from roboquant.backtest.metrics import summarize_performance
from roboquant.backtest.walkforward import walk_forward_optimize
from roboquant.optimization.search import grid_search_params
from roboquant.execution.paper import PaperBroker
from roboquant.execution.alpaca import AlpacaBroker
from roboquant.execution.ibkr import IBKRBroker

STRATEGIES = {
    "sma_crossover": SMACrossover,
    "rsi_mean_reversion": RSIMeanReversion,
    "volatility_breakout": VolatilityBreakout,
}

def parse_json_arg(s, default=None):
    if s is None:
        return default
    return json.loads(s)

def run_backtest(args):
    tickers = args.tickers.split(",")
    data = load_data(
        tickers=tickers,
        start=args.start,
        end=args.end,
        interval=args.interval,
        source=args.source,
        csv_path=args.csv_path,
    )
    StrategyCls = STRATEGIES[args.strategy]
    strategy = StrategyCls(**parse_json_arg(args.params, {}))

    engine = BacktestEngine(
        commission_bps=args.commission_bps,
        slippage_bps=args.slippage_bps,
        allow_short=args.allow_short,
        risk_per_trade=args.risk_per_trade,
        initial_capital=args.capital,
    )

    results = {}
    for sym, df in data.items():
        bt_res = engine.run_backtest(df, strategy)
        perf = summarize_performance(bt_res["equity_curve"], bt_res["trades"], df)
        results[sym] = {"performance": perf, "trades": bt_res["trades"]}

    for sym, out in results.items():
        print(f"\n=== {sym} ===")
        for k, v in out["performance"].items():
            print(f"{k}: {v}")
        print(f"trades: {len(out['trades'])}")

def run_optimize(args):
    tickers = args.tickers.split(",")
    data = load_data(
        tickers=tickers,
        start=args.start,
        end=args.end,
        interval=args.interval,
        source=args.source,
        csv_path=args.csv_path,
    )
    StrategyCls = STRATEGIES[args.strategy]
    grid = parse_json_arg(args.grid, {})
    wf = parse_json_arg(args.walkforward, None)

    # Single‑asset optimize for simplicity; extend to basket by aggregating metrics
    sym = tickers[0]
    df = data[sym]

    if wf:
        best, leaderboard = walk_forward_optimize(
            df, StrategyCls, grid,
            train_years=wf.get("train_years", 4),
            test_years=wf.get("test_years", 1),
            splits=wf.get("splits", 3),
            commission_bps=args.commission_bps,
            slippage_bps=args.slippage_bps,
            risk_per_trade=args.risk_per_trade,
            allow_short=args.allow_short,
            initial_capital=args.capital,
        )
    else:
        best, leaderboard = grid_search_params(
            df, StrategyCls, grid,
            commission_bps=args.commission_bps,
            slippage_bps=args.slippage_bps,
            risk_per_trade=args.risk_per_trade,
            allow_short=args.allow_short,
            initial_capital=args.capital,
        )

    print("\nBest parameters:", best["params"])
    print("Validation metric:", best["metric_name"], best["metric_value"])
    print("\nTop results:")
    for row in leaderboard[:10]:
        print(row)

def run_live(args):
    tickers = args.tickers.split(",")
    StrategyCls = STRATEGIES[args.strategy]
    params = parse_json_arg(args.params, {})
    strategy = StrategyCls(**params)

    # Lightweight: fetch last N days via yahoo for signal; place market orders on chosen broker
    data = load_data(tickers=tickers, start=args.start, end=args.end, interval=args.interval)

    if args.broker == "alpaca":
        broker = AlpacaBroker()
    elif args.broker == "ibkr":
        broker = IBKRBroker()
    else:
        broker = PaperBroker(cash=args.capital)

    engine = BacktestEngine(
        commission_bps=args.commission_bps,
        slippage_bps=args.slippage_bps,
        allow_short=args.allow_short,
        risk_per_trade=args.risk_per_trade,
        initial_capital=args.capital,
    )

    for sym, df in data.items():
        # Use last bar to decide signal, size via risk‑based against ATR stop
        signal, qty = engine.decide_live_order(df, strategy, capital=args.capital)
        if signal == 0 or qty == 0:
            print(f"{sym}: No trade signal.")
            continue

        side = "buy" if signal > 0 else "sell"
        print(f"{sym}: {side.upper()} {qty} shares (paper or live based on broker).")
        broker.market_order(symbol=sym, qty=qty, side=side)

def main():
    p = argparse.ArgumentParser(description="RoboQuant CLI")
    sub = p.add_subparsers(dest="cmd")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--tickers", required=True, help="Comma‑separated symbols (e.g., SPY,QQQ)")
    common.add_argument("--start", default="2015-01-01")
    common.add_argument("--end", default=None)
    common.add_argument("--interval", default="1d")
    common.add_argument("--source", default="yahoo")
    common.add_argument("--csv-path", dest="csv_path", default=None)
    common.add_argument("--strategy", choices=list(STRATEGIES.keys()), required=True)
    common.add_argument("--params", default=None, help="JSON strategy params, e.g. '{\"fast\":20,\"slow\":100}'")
    common.add_argument("--commission-bps", type=float, default=1.0)
    common.add_argument("--slippage-bps", type=float, default=1.0)
    common.add_argument("--risk-per-trade", type=float, default=0.01)
    common.add_argument("--allow-short", action="store_true")
    common.add_argument("--capital", type=float, default=100000.0)

    bt = sub.add_parser("backtest", parents=[common])
    bt.set_defaults(func=run_backtest)

    opt = sub.add_parser("optimize", parents=[common])
    opt.add_argument("--grid", required=True, help="JSON param grid")
    opt.add_argument("--walkforward", default=None, help="JSON walk‑forward config")
    opt.set_defaults(func=run_optimize)

    live = sub.add_parser("live", parents=[common])
    live.add_argument("--broker", choices=["paper", "alpaca", "ibkr"], default="paper")
    live.set_defaults(func=run_live)

    args = p.parse_args()
    if not hasattr(args, "func"):
        p.print_help()
    else:
        args.func(args)

if __name__ == "__main__":
    main()
