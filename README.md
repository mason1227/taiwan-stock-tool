# 📈 Taiwan Stock Data Tool

A small, focused command-line tool that fetches **daily price data for any
Taiwan-listed stock**, computes moving averages and key statistics, exports the
data to CSV, and renders a clean price + volume chart — all from a single
command.

Built with Python using the free [FinMind](https://finmindtrade.com/) open data
API. No API key required to get started.

![Sample chart for TSMC (2330)](docs/sample_chart.png)

---

## ✨ Features

- 📥 **Fetch** daily OHLCV data for any TWSE/TPEx stock by ID or name
- 📊 **Moving averages** — MA5, MA20, MA60 computed automatically
- 🧮 **Summary stats** — period return, high/low, average volume, most volatile day
- 🖼️ **Clean chart** — close price + moving averages, with a color-coded volume panel
- 💾 **CSV export** — tidy, analysis-ready data
- 🛠️ **Zero config** — runs without an API token (set one only if you need a higher rate limit)

---

## 🚀 Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run it (TSMC, last 6 months by default)
python taiwan_stock_tool.py --id 2330
```

Outputs land in the `output/` folder:

```
output/2330_prices.csv     # tidy daily data + moving averages
output/2330_chart.png      # price + volume chart
```

---

## 📚 Usage examples

```bash
# Look back a custom number of months
python taiwan_stock_tool.py --id 2317 --months 12

# Use an explicit date range
python taiwan_stock_tool.py --id 2454 --start 2025-01-01 --end 2025-12-31

# Pass a name instead of an ID (a few common stocks are mapped)
python taiwan_stock_tool.py --name 台積電 --months 3
```

| Flag | Description | Default |
|------|-------------|---------|
| `--id` | Stock ID, e.g. `2330` | — |
| `--name` | Stock name, e.g. `台積電` / `TSMC` | — |
| `--start` | Start date `YYYY-MM-DD` | `--months` ago |
| `--end` | End date `YYYY-MM-DD` | today |
| `--months` | Look-back window if `--start` is omitted | `6` |
| `--outdir` | Output folder | `output` |

---

## 🔑 Optional: higher rate limit

The tool works without a token for light use. For heavier usage, register for a
free token at [finmindtrade.com](https://finmindtrade.com/) and set it:

```bash
export FINMIND_TOKEN="your_token_here"
```

The tool picks it up automatically.

---

## 🧱 Tech

`Python` · `pandas` · `matplotlib` · `requests` · `FinMind API`

The code is intentionally small and readable: data fetching, enrichment,
summary, and plotting are each their own function, with clear error handling for
network failures, rate limits, and empty results.

---

## 📝 Notes

- Data covers Taiwan trading days only (markets are closed on weekends/holidays).
- This tool is for data exploration and education — it is **not** investment advice.

---

## 👤 Author

**Chia-Hsun Wu** — Computer Science (National Chengchi University),
incoming M.S. in Data Science at National Yang Ming Chiao Tung University (NYCU).

Building Python tools for **web scraping, automation, and data pipelines**.
