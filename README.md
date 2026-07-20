# Amazon & Flipkart Price Tracker

A local Python application that will record product prices from Amazon India and Flipkart. It runs once per command invocation; it contains no Windows Task Scheduler logic, so the same application can later run from cron or a cloud scheduler.

## Phase 1 status

The local SQLite database, logging, URL detection, product addition, and Amazon extractor are ready. The Amazon extractor still needs a live product-page test before it can be considered verified. Flipkart extraction, comparison, and the Windows launcher follow in later phases.

## Project layout

```
main.py                 Command-line entry point
database.py             SQLite schema and queries
config.py               Local paths and rotating logging
price_checker.py        Future check orchestration (scheduler-independent)
notifier.py             Notification interface (currently logging only)
trackers/               Future Amazon/Flipkart-specific extractors
data/prices.db          Created automatically; local data, not committed
logs/price_tracker.log  Created automatically; rotating execution log
```

Prices are stored as integer paise (for example, ₹5,999 is `599900`), avoiding floating-point rounding errors. A later report will label lows as **lowest price since this application started tracking**; it will never claim a historical lowest price from before tracking began.

## Installation on Windows

Open PowerShell in this folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use this one-time, current-user setting, then open a new PowerShell window:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Playwright is listed as a fallback for sites that do not work through normal HTTP requests. We will install its browser only if testing shows it is needed:

```powershell
python -m playwright install chromium
```

## Current commands

```powershell
python main.py init
python main.py add "https://www.amazon.in/dp/EXAMPLE"
python main.py add "https://www.flipkart.com/example/p/EXAMPLE"
python main.py list
python main.py history 1
```

`add` accepts only valid Amazon India or Flipkart URLs and prevents the same normalised URL from being added twice. It uses a temporary product name until the first successful live check. `check` remains inactive until its platform extractors are tested. Run `python main.py --help` to see command help.

## Later scheduling design

```
Windows Task Scheduler / cron / cloud scheduler
                    ↓
             python main.py check
                    ↓
          same tracking application + SQLite
```

The Phase 6 Windows launcher and complete Task Scheduler walkthrough will be added after manual product checks are working.

## Security

No credentials are stored in this project. If a future notifier needs secrets, they will be read from environment variables; `.env` is already ignored by Git.
