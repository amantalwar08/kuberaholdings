# RoboQuant — Modular Robo‑Investing Platform (Starter Kit)

> Educational, modular template for a professional‑grade robo‑advisor: data ingestion, strategies, backtesting, parameter search, walk‑forward validation, and live execution via broker adapters (Alpaca, IBKR).

**What’s included**
- Clean project layout (`roboquant/` package) with clear interfaces
- Data loaders (CSV or Yahoo Finance via `yfinance`)
- Core indicators (SMA, RSI, ATR)
- Strategies: SMA Crossover, RSI Mean Reversion, Volatility Breakout
- Event‑driven backtester (next‑bar execution to avoid look‑ahead bias)
- Risk + position sizing (fixed‑fraction, risk‑based using stop distance)
- Metrics (CAGR, Sharpe, Sortino, Max Drawdown, Win rate, etc.)
- Walk‑forward optimization (rolling train/test) + grid/random search
- Execution brokers
  - **PaperBroker** (simulated)
  - **AlpacaBroker** (paper/live) — requires API keys
  - **IBKRBroker** (via `ib_insync`) — requires TWS or IB Gateway
- YAML config + one‑command CLI (`python main.py ...`)
- Examples for backtest, optimize, and live trade

> **Important**: This is for education/testing and ships with paper‑trading defaults. Markets involve risk. Use a small paper account before any live deployment. You are responsible for compliance with your local laws and broker terms.

---

## Quickstart

### 1) Create a virtual environment & install deps
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2) Run a sample backtest (SMA crossover on SPY)
```bash
python main.py backtest \
  --tickers SPY \
  --start 2015-01-01 --end 2025-08-01 \
  --strategy sma_crossover \
  --params '{"fast": 20, "slow": 100}'
```

### 3) Grid search parameters (walk‑forward optional)
```bash
python main.py optimize \
  --tickers SPY \
  --start 2015-01-01 --end 2025-08-01 \
  --strategy sma_crossover \
  --grid '{"fast": [10,20,50], "slow": [100,150,200]}' \
  --walkforward '{"train_years": 4, "test_years": 1, "splits": 3}'
```

### 4) Live trading (paper) with Alpaca
Set environment variables:
```bash
export ALPACA_API_KEY_ID=YOUR_KEY
export ALPACA_API_SECRET_KEY=YOUR_SECRET
export ALPACA_BASE_URL=https://paper-api.alpaca.markets
```
Then run:
```bash
python main.py live \
  --tickers SPY \
  --strategy sma_crossover \
  --params '{"fast": 20, "slow": 100}' \
  --broker alpaca \
  --capital 100000 --risk-per-trade 0.01
```

### 5) Live trading (paper) with IBKR
- Install TWS or IB Gateway. Enable API with socket port (default 7497 for paper).
- Set env (optional): `IBKR_HOST=127.0.0.1 IBKR_PORT=7497 IBKR_CLIENT_ID=123`
```bash
python main.py live \
  --tickers SPY \
  --strategy sma_crossover \
  --params '{"fast": 20, "slow": 100}' \
  --broker ibkr \
  --capital 100000 --risk-per-trade 0.01
```

---

## Project Structure

```
roboquant/
  README.md
  requirements.txt
  main.py
  config/example.yaml
  roboquant/
    data/data_loader.py
    strategy/base.py
    strategy/sma_crossover.py
    strategy/rsi_mean_reversion.py
    strategy/volatility_breakout.py
    backtest/engine.py
    backtest/metrics.py
    backtest/walkforward.py
    portfolio/position_sizing.py
    execution/broker_base.py
    execution/paper.py
    execution/alpaca.py
    execution/ibkr.py
    optimization/search.py
    utils/logger.py
    indicators.py
  examples/
    run_backtest.py
    run_live.py
```

---

## Notes & Best Practices

- **Data**: For robust research, prefer institutional‑grade feeds (Polygon.io, Intrinio, Quandl/Nasdaq, Tiingo). This starter supports CSV and Yahoo for convenience.
- **Costs/Slippage**: Tweak `commission_bps` and `slippage_bps` in CLI or config; real‑world results are sensitive to microstructure.
- **Walk‑Forward**: Use multiple rolling splits to reduce overfitting and get out‑of‑sample stats.
- **Risk**: Prefer risk‑based sizing with a defensible stop (e.g., 2×ATR). Beware parameter data‑mining.
- **Compliance**: Add audit logs, order confirms, client suitability/IPS modules, and supervisory alerts before real clients.
- **Extensibility**: Add new strategies by subclassing `Strategy` and implement `generate_signals`.
