# Binance Futures Testnet Trading Bot

A production-quality CLI tool for placing orders on the **Binance Futures Testnet (USDT-M)** using raw REST API calls with HMAC-SHA256 authentication.

Supports **MARKET**, **LIMIT**, and **STOP_MARKET** order types with automatic retry, input validation, and structured logging.

---

## Features

- **Raw REST API** — no wrapper libraries, direct HMAC-SHA256 signed requests
- **3 order types** — MARKET, LIMIT (GTC), STOP_MARKET
- **Input validation** — Pydantic v2 with cross-field checks
- **Retry with backoff** — automatic exponential backoff on 429/5xx errors
- **`--dry-run` mode** — validate and preview orders without sending them
- **Account info** — view wallet balances and open positions
- **Structured logging** — rotating file handler (DEBUG) + console (WARNING), secrets redacted
- **Rich CLI output** — colored panels, tables, and clear error messages
- **Type-checked** — strict `mypy` configuration passes

---

## Prerequisites

- **Python 3.9+**
- A **Binance Futures Testnet** account with API keys  
  → [https://testnet.binancefuture.com](https://testnet.binancefuture.com)

---

## Setup

```bash
# 1. Clone the repository
git clone <repo-url>
cd trading_bot

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure API keys
cp .env.example .env
# Edit .env and paste your testnet API key and secret
```

### Getting Testnet API Keys

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Navigate to **API Key** in the sidebar
4. Generate a new key pair and copy both the API Key and Secret into your `.env` file

---

## Usage

All commands are run from the `trading_bot/` directory.

### Market Order

```bash
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.002
```

### Limit Order

```bash
python cli.py place-order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000
```

### Stop Market Order

```bash
python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.002 --stop-price 80000
```

### Dry Run (validate without sending)

```bash
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.002 --dry-run
```

### Account Info

```bash
python cli.py account-info
```

### Help

```bash
python cli.py --help
python cli.py place-order --help
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Type Checking

```bash
mypy bot/ cli.py
```

---

## Log Files

| Location | Level | Contents |
|---|---|---|
| `logs/trading_bot.log` | DEBUG | Full request/response bodies, timestamps, all events |
| Console (stderr) | WARNING | Only errors and warnings — keeps CLI output clean |

The `logs/` directory is auto-created on first run. Log files rotate at 5 MB with 3 backups.

> **Note:** The API secret is never written to log files. Signatures are redacted.

---

## Assumptions

- **USDT-M Futures only** — this bot targets the Binance USDT-margined futures testnet.
- **GTC for LIMIT orders** — all limit orders use `timeInForce: GTC` (Good Till Cancelled).
- **No websocket streaming** — this is a CLI-based order placement tool, not a live trading engine.
- **Testnet only** — the base URL is hardcoded to `https://testnet.binancefuture.com`. Do **not** point this at production without understanding the risks.
- **Single order per invocation** — each CLI call places one order.
- **Minimum notional** — the testnet enforces a 100 USDT minimum notional value per order.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py            # Package marker
│   ├── client.py              # BinanceClient — API signing, HTTP, retry, error handling
│   ├── orders.py              # OrderManager — builds and places orders
│   ├── validators.py          # Pydantic v2 input validation
│   └── logging_config.py      # Rotating file + console log handlers
├── tests/
│   ├── __init__.py            # Tests package marker
│   ├── test_validators.py     # Validation logic tests
│   └── test_client.py         # Signing, redaction, and mock API tests
├── cli.py                     # Typer CLI entry point
├── requirements.txt           # Pinned dependencies (runtime + dev)
├── mypy.ini                   # Strict type-checking configuration
├── .env.example               # API key template
├── .gitignore                 # Excludes .env, logs/, __pycache__
├── README.md                  # This file
├── logs/                      # Auto-created at runtime (gitignored)
└── sample_logs/
    ├── market_order.log       # Example log output (market)
    └── limit_order.log        # Example log output (limit)
```
