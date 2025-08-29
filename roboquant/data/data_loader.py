from typing import Dict, List, Optional
import pandas as pd
import datetime as dt

def _from_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    # expected columns: datetime, open, high, low, close, volume
    dt_col = "datetime" if "datetime" in df.columns else "Date"
    df[dt_col] = pd.to_datetime(df[dt_col])
    df = df.rename(columns={
        dt_col: "datetime",
        "Open": "open", "High": "high", "Low": "low", "Close": "close", "Adj Close": "adj_close", "Volume": "volume",
        "open": "open", "high": "high", "low": "low", "close": "close", "volume": "volume"
    })
    df = df.set_index("datetime").sort_index()
    return df[["open","high","low","close","volume"]].dropna()

def _from_yahoo(ticker: str, start: Optional[str], end: Optional[str], interval: str) -> pd.DataFrame:
    import yfinance as yf
    kwargs = {}
    if start: kwargs["start"] = start
    if end: kwargs["end"] = end
    if interval: kwargs["interval"] = interval
    df = yf.download(ticker, **kwargs, progress=False, auto_adjust=False)
    if df.empty:
        raise ValueError(f"No data for {ticker}")
    df = df.rename(columns=str.lower)
    df.index.name = "datetime"
    return df[["open","high","low","close","volume"]].dropna()

def load_data(tickers: List[str], start: Optional[str]=None, end: Optional[str]=None, interval: str="1d",
              source: str="yahoo", csv_path: Optional[str]=None) -> Dict[str, pd.DataFrame]:
    out = {}
    for t in tickers:
        if source == "csv":
            if not csv_path:
                raise ValueError("csv_path required for source=csv")
            path = csv_path if len(tickers)==1 else f"{csv_path.rstrip('/')}/{t}.csv"
            out[t] = _from_csv(path)
        elif source == "yahoo":
            out[t] = _from_yahoo(t, start, end, interval)
        else:
            raise ValueError("Unsupported source. Use 'yahoo' or 'csv'.")
    return out
