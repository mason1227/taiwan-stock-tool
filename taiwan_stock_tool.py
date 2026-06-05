"""
Taiwan Stock Data Tool
======================

A small command-line tool that fetches daily price data for any Taiwan-listed
stock, computes moving averages and basic statistics, exports the data to CSV,
and renders a clean price + volume chart as a PNG.

Data source: FinMind open API (https://finmindtrade.com/) — works without a
token for light usage; set FINMIND_TOKEN for a higher rate limit.

Usage:
    python taiwan_stock_tool.py --id 2330
    python taiwan_stock_tool.py --id 2317 --start 2025-01-01 --end 2025-12-31
    python taiwan_stock_tool.py --name 台積電 --months 3

Author: Chia-Hsun Wu
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta

import matplotlib

matplotlib.use("Agg")  # headless backend so it works on any machine / server
import matplotlib.pyplot as plt
import pandas as pd
import requests

FINMIND_URL = "https://api.finmindtrade.com/api/v4/data"

# A few common stocks so users can pass a name instead of a numeric ID.
NAME_TO_ID = {
    "台積電": "2330",
    "tsmc": "2330",
    "鴻海": "2317",
    "foxconn": "2317",
    "聯發科": "2454",
    "mediatek": "2454",
    "台達電": "2308",
    "聯電": "2303",
    "中華電": "2412",
    "國泰金": "2882",
    "富邦金": "2881",
    "0050": "0050",  # Yuanta Taiwan 50 ETF
}

# Friendly English labels for chart titles (falls back to the raw ID).
ID_TO_LABEL = {
    "2330": "TSMC (2330)",
    "2317": "Foxconn / Hon Hai (2317)",
    "2454": "MediaTek (2454)",
    "2308": "Delta Electronics (2308)",
    "2303": "UMC (2303)",
    "2412": "Chunghwa Telecom (2412)",
    "2882": "Cathay Financial (2882)",
    "2881": "Fubon Financial (2881)",
    "0050": "Yuanta Taiwan 50 ETF (0050)",
}


def resolve_stock_id(stock_id: str | None, name: str | None) -> str:
    """Turn either a raw ID or a friendly name into a numeric stock ID."""
    if stock_id:
        return stock_id.strip()
    if name:
        key = name.strip().lower()
        if key in NAME_TO_ID:
            return NAME_TO_ID[key]
        raise ValueError(
            f"Unknown stock name '{name}'. Pass a numeric --id instead "
            f"(e.g. --id 2330)."
        )
    raise ValueError("You must provide either --id or --name.")


def fetch_prices(stock_id: str, start: str, end: str) -> pd.DataFrame:
    """Fetch daily OHLCV price data from FinMind and return a clean DataFrame."""
    params = {
        "dataset": "TaiwanStockPrice",
        "data_id": stock_id,
        "start_date": start,
        "end_date": end,
    }
    headers = {}
    token = os.environ.get("FINMIND_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        resp = requests.get(FINMIND_URL, params=params, headers=headers, timeout=30)
    except requests.RequestException as exc:
        raise SystemExit(f"Network error talking to FinMind: {exc}")

    if resp.status_code == 402:
        raise SystemExit(
            "FinMind rate limit reached (HTTP 402). Wait an hour or set a "
            "FINMIND_TOKEN for a higher limit."
        )

    payload = resp.json()
    if payload.get("status") != 200:
        raise SystemExit(f"FinMind error: {payload.get('msg', 'unknown error')}")

    rows = payload.get("data", [])
    if not rows:
        raise SystemExit(
            f"No data for stock {stock_id} between {start} and {end}. "
            f"Check the ID and date range (markets are closed on weekends/holidays)."
        )

    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    # Rename to clearer column names.
    df = df.rename(
        columns={
            "max": "high",
            "min": "low",
            "Trading_Volume": "volume",
            "Trading_money": "turnover",
        }
    )
    return df


def enrich(df: pd.DataFrame) -> pd.DataFrame:
    """Add moving averages and daily return columns."""
    df["MA5"] = df["close"].rolling(5).mean()
    df["MA20"] = df["close"].rolling(20).mean()
    df["MA60"] = df["close"].rolling(60).mean()
    df["daily_return_%"] = df["close"].pct_change() * 100
    return df


def summarize(df: pd.DataFrame, label: str) -> str:
    """Build a short human-readable summary of the period."""
    first, last = df.iloc[0], df.iloc[-1]
    pct = (last["close"] - first["close"]) / first["close"] * 100
    return "\n".join(
        [
            f"Summary for {label}",
            "-" * 40,
            f"Period          : {first['date'].date()} -> {last['date'].date()}",
            f"Trading days    : {len(df)}",
            f"First close     : {first['close']:.2f}",
            f"Last close      : {last['close']:.2f}",
            f"Change          : {pct:+.2f}%",
            f"Period high     : {df['high'].max():.2f}",
            f"Period low      : {df['low'].min():.2f}",
            f"Avg volume      : {df['volume'].mean():,.0f} shares",
            f"Most volatile day: {df['daily_return_%'].abs().max():.2f}% move",
        ]
    )


def plot(df: pd.DataFrame, label: str, out_path: str) -> None:
    """Render a price+MA line chart with a volume sub-panel."""
    fig, (ax_price, ax_vol) = plt.subplots(
        2, 1, figsize=(12, 7), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )

    ax_price.plot(df["date"], df["close"], label="Close", color="#1a1a1a", linewidth=1.6)
    ax_price.plot(df["date"], df["MA5"], label="MA5", color="#e8743b", linewidth=1.1)
    ax_price.plot(df["date"], df["MA20"], label="MA20", color="#2e8b57", linewidth=1.1)
    ax_price.plot(df["date"], df["MA60"], label="MA60", color="#3b6fe8", linewidth=1.1)
    ax_price.set_title(f"{label} — Daily Close & Moving Averages", fontsize=14, weight="bold")
    ax_price.set_ylabel("Price (TWD)")
    ax_price.legend(loc="upper left", frameon=False)
    ax_price.grid(True, alpha=0.25)

    colors = ["#d64545" if c >= o else "#3a9d4e"
              for o, c in zip(df["open"], df["close"])]
    ax_vol.bar(df["date"], df["volume"], color=colors, width=1.0)
    ax_vol.set_ylabel("Volume")
    ax_vol.grid(True, alpha=0.25)

    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Fetch Taiwan stock daily prices, export CSV, and plot a chart.",
    )
    p.add_argument("--id", dest="stock_id", help="Stock ID, e.g. 2330")
    p.add_argument("--name", help="Stock name, e.g. 台積電 / TSMC")
    p.add_argument("--start", help="Start date YYYY-MM-DD")
    p.add_argument("--end", help="End date YYYY-MM-DD (default: today)")
    p.add_argument("--months", type=int, default=6,
                   help="If --start is omitted, look back this many months (default 6)")
    p.add_argument("--outdir", default="output", help="Output folder (default: output)")
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    try:
        stock_id = resolve_stock_id(args.stock_id, args.name)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    end = args.end or date.today().isoformat()
    start = args.start or (date.today() - timedelta(days=args.months * 31)).isoformat()
    label = ID_TO_LABEL.get(stock_id, f"Stock {stock_id}")

    print(f"Fetching {label} from {start} to {end} ...")
    df = enrich(fetch_prices(stock_id, start, end))

    os.makedirs(args.outdir, exist_ok=True)
    csv_path = os.path.join(args.outdir, f"{stock_id}_prices.csv")
    png_path = os.path.join(args.outdir, f"{stock_id}_chart.png")

    df.to_csv(csv_path, index=False)
    plot(df, label, png_path)

    print()
    print(summarize(df, label))
    print()
    print(f"Saved CSV   -> {csv_path}")
    print(f"Saved chart -> {png_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
