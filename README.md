# A-Share Quant Skill

A-share quant decision assistant for Hermes Agent and manual trading workflows.

This project focuses on **screening, backtesting-ready watchlists, realtime monitoring, news/hotspot fusion, and conditional manual-trading plans** for China's A-share market. It does **not** place orders automatically.

## Features

- Trend-pullback and dragon-leader style screening.
- Offline CSV daily-bar screening.
- Realtime watchlist alerts through public quote sources.
- Online dragon-leader snapshot using EastMoney full-market data with AkShare fallback.
- 7x24 finance news hotspot fusion from public web headlines.
- Markdown reports and machine-readable JSON output.
- Manual confirmation first: no automatic trading, no guaranteed-return claims.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[online]'
```

For test/development usage:

```bash
pip install -e '.[dev,online]'
pytest -q
```

## Quick Start

### 1. Generate a sample watchlist

```bash
ashare-run-screen --sample --output reports/watchlist.md --json-output reports/watchlist.json
```

### 2. Download daily bars with AkShare

```bash
ashare-download-daily --symbols 600000,000001 --start 20250101 --end 20251231 --output-dir data/raw/daily
```

### 3. Screen local CSV data

```bash
ashare-run-screen --data-dir data/raw/daily --strategy dragon-leader --output reports/dragon_watchlist.md --json-output reports/dragon_watchlist.json
```

### 4. Run one realtime alert cycle

```bash
ashare-watch-realtime --watchlist reports/watchlist.json --once --alert-log reports/realtime_alerts.log
```

### 5. Generate an online dragon-leader snapshot

```bash
ashare-screen-online-dragon \
  --top 30 \
  --min-pct-chg 5 \
  --min-amount 50000000 \
  --news-source guzhang \
  --output reports/online_dragon_watchlist.md \
  --json-output reports/online_dragon_watchlist.json
```

## Hermes Skill Usage

This repository includes `SKILL.md`, so it can be installed or referenced as a Hermes Agent skill. The intended behavior is to help an agent:

- build or run A-share screening workflows;
- produce watchlists and conditional buy/observe/stop plans;
- combine realtime quote snapshots with news hotspots;
- keep human confirmation in the loop;
- avoid automatic trading or unsupported certainty.

## Data Sources

The project uses public/free sources where possible:

- EastMoney quote APIs for realtime quote snapshots.
- AkShare for optional historical and fallback market data.
- Public 7x24 finance headlines for hotspot extraction.

Public data sources may change formats, rate-limit requests, or become unavailable. Always validate outputs before trading decisions.

## Risk Notice

This project is for research, screening, and manual decision support only.

- It does not provide financial advice.
- It does not guarantee returns.
- It does not automatically place orders.
- Any trading decision requires independent human confirmation and risk control.

## Repository Hygiene

Generated data and reports are intentionally ignored by git:

- `data/raw/`
- `reports/`
- `*.pyc`, `__pycache__/`, `.pytest_cache/`

Keep only source code, tests, sample data, and documentation in public releases.

## Development

```bash
pytest -q
python -m compileall src tests
```

## License

MIT License. See `LICENSE`.
