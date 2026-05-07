---
name: ashare-quant
description: Use when building or running A-share quant screening, dragon-leader watchlists, realtime quote monitoring, news hotspot fusion, and manual trading decision-support workflows. Keeps human confirmation and risk controls in the loop; does not automate orders.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [quant, a-share, trading, screening, backtesting, realtime, dragon-leader, akshare]
    related_skills: [quant-trading-systems]
---

# A-Share Quant Skill

## Overview

This skill helps Hermes operate the `ashare-quant` project: an A-share market screening and manual decision-support toolkit. It focuses on watchlist generation, dragon-leader style screening, realtime quote monitoring, news/hotspot fusion, and risk-aware report writing.

The core principle is **manual confirmation first**. The project may produce candidates, observations, triggers, invalidation conditions, and position-size suggestions, but it must not claim certainty or place orders automatically.

## When to Use

Use this skill when the user asks to:

- screen A-share candidates from local CSV daily bars;
- generate a trend-pullback or dragon-leader watchlist;
- monitor realtime quotes and emit alerts;
- fetch an online full-market dragon-leader snapshot;
- combine public finance headlines with market candidates;
- produce conditional buy/observe/stop plans;
- package or run the `/a-share-quant` project.

Do not use it for:

- automatic order placement;
- guaranteed-profit predictions;
- personalized financial advice without risk framing;
- handling private brokerage credentials.

## Project Layout

Expected repository layout:

```text
/a-share-quant
├── pyproject.toml
├── README.md
├── SKILL.md
├── src/ashare_quant/
│   ├── cli/download_daily.py
│   ├── cli/run_screen.py
│   ├── cli/watch_realtime.py
│   ├── cli/screen_online_dragon.py
│   ├── realtime/
│   ├── news/
│   ├── strategies/
│   ├── screening/
│   └── reports/
├── tests/
├── configs/
└── data/news_headlines_sample.txt
```

Generated local artifacts should remain untracked:

- `data/raw/`
- `reports/`
- `__pycache__/`
- `.pytest_cache/`

## Setup

```bash
cd /a-share-quant
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[online]'
```

For tests:

```bash
pip install -e '.[dev,online]'
pytest -q
```

## Main Commands

### Sample watchlist

```bash
ashare-run-screen \
  --sample \
  --output reports/watchlist.md \
  --json-output reports/watchlist.json
```

### Download daily bars

```bash
ashare-download-daily \
  --symbols 600000,000001 \
  --start 20250101 \
  --end 20251231 \
  --output-dir data/raw/daily
```

### Screen local CSV data

```bash
ashare-run-screen \
  --data-dir data/raw/daily \
  --strategy dragon-leader \
  --output reports/dragon_watchlist.md \
  --json-output reports/dragon_watchlist.json
```

### Realtime alert cycle

```bash
ashare-watch-realtime \
  --watchlist reports/watchlist.json \
  --once \
  --alert-log reports/realtime_alerts.log
```

### Online dragon-leader snapshot

```bash
ashare-screen-online-dragon \
  --top 30 \
  --min-pct-chg 5 \
  --min-amount 50000000 \
  --news-source guzhang \
  --output reports/online_dragon_watchlist.md \
  --json-output reports/online_dragon_watchlist.json
```

## Decision Report Rules

When summarizing outputs for the user:

1. State snapshot freshness first: `current`, `stale`, or `unknown`.
2. Separate market evidence from action suggestions.
3. Use conditional language:
   - `空仓观察`
   - `不追高，等回踩`
   - `观察仓试错`
   - `突破确认后加仓观察`
4. Include invalidation conditions and max position fraction when discussing entries.
5. Flag high-risk cases:
   - new stocks / `N` names;
   - abnormal moves;
   - very high turnover;
   - stale snapshots;
   - weak news/market resonance.
6. Never say “必买”, “稳赚”, “确定上涨”, or similar certainty claims.

## Data Source Notes

- EastMoney realtime APIs are used for quote snapshots.
- AkShare is used for historical data and fallback snapshots where available.
- Public 7x24 finance headlines can be parsed for hotspot scoring.
- Public endpoints may change or fail; handle network errors as data-quality issues, not trading signals.

## Verification Checklist

Before publishing or relying on results:

- [ ] `pytest -q` passes.
- [ ] `python -m compileall src tests` passes.
- [ ] No secrets/tokens/private chat IDs are present.
- [ ] Generated data and reports are excluded from git.
- [ ] README and command examples match actual console scripts.
- [ ] Risk notice is present in public documentation.

## Common Pitfalls

1. **Treating a stale snapshot as a live buy signal.** If the latest quote date is older than the latest trading day, only historical observation is allowed.
2. **Committing generated market data.** Keep `data/raw/` and `reports/` out of the public repo unless deliberately adding small sanitized samples.
3. **Overstating actionability.** Strong candidates still need confirmation, invalidation, and position sizing.
4. **Assuming public data is stable.** EastMoney, AkShare, and public news pages can change schemas without warning.
5. **Letting the agent auto-trade.** This skill is for decision support, not execution.
