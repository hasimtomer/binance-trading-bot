# 🤖 Binance Futures Testnet Trading Bot

A professional, OOP-structured Python trading bot for **Binance USDT-M Futures Testnet**.
Built with clean, modular code, coloured CLI output, rotating log files, retry logic,
and full input validation — ready for internship submission.

---

## 📋 Table of Contents

- [Project Overview](#project-overview)
- [Features](#features)
- [Folder Structure](#folder-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Binance Testnet Setup](#binance-testnet-setup)
- [Configuration](#configuration)
- [How to Run](#how-to-run)
- [Example Output](#example-output)
- [Architecture](#architecture)
- [Error Handling & Retry](#error-handling--retry)
- [Logging](#logging)

---

## Project Overview

This bot connects to the **Binance Futures Testnet** (paper-trading environment) and
lets you:

- Place **MARKET BUY / SELL** orders via a simple CLI
- View your **account balance** across all assets
- Check the **mark price** of any futures symbol
- Monitor **open positions** in real time
- Review **recent order history**

All API calls include automatic retry with exponential backoff, timestamp logging to
rotating files, and coloured console output for easy readability.

---

## Features

| Feature | Details |
|---|---|
| Market Orders | BUY / SELL with quantity & reduce-only support |
| Account Balance | Displays balance, available margin, unrealised PnL |
| Symbol Price | Mark price, index price, funding rate |
| Open Positions | LONG / SELL amounts with PnL colouring |
| Order History | Last N orders per symbol |
| Retry Mechanism | Exponential back-off (3 attempts, 2 s base delay) |
| Input Validation | Symbol, side, quantity all validated before API call |
| Logging | Console (coloured) + rotating file (`logs/`) |
| Config via .env | API keys never hard-coded |
| OOP Design | `BinanceClient` + `TradingManager` separation |

---

## Folder Structure

```
trading_bot/
│
├── app/
│   ├── __init__.py     # Package marker + metadata
│   ├── client.py       # BinanceClient — wraps UMFutures API
│   ├── trading.py      # TradingManager — high-level operations
│   ├── logger.py       # Logging config (file + coloured console)
│   └── utils.py        # Validators, retry decorator, display helpers
│
├── logs/               # Auto-created; rotating daily log files
│
├── .env.example        # Template — copy to .env and add your keys
├── .env                # Your actual credentials (git-ignored)
├── requirements.txt    # Python dependencies
├── README.md           # This file
└── main.py             # CLI entry point
```

---

## Prerequisites

- **Python 3.9+**
- A free **GitHub account** (used to log in to the Binance Testnet)
- Internet connection

---

## Installation

```bash
# 1. Clone or download the project
git clone https://github.com/yourname/trading-bot.git
cd trading-bot

# 2. (Recommended) Create a virtual environment
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Binance Testnet Setup

### Step 1 — Open the Testnet

Go to **[https://testnet.binancefuture.com](https://testnet.binancefuture.com)**

### Step 2 — Log in with GitHub

Click **"Log In with GitHub"** on the top-right. Authorise the OAuth app.

### Step 3 — Generate API Keys

1. After logging in, click **"API Key"** in the top navigation bar.
2. Click **"Generate Key"**.
3. Copy the displayed **API Key** and **Secret Key** — the secret is only shown once!

### Step 4 — Fund your Testnet Wallet

Your account starts with virtual USDT. If the balance is 0, use the
**"Asset"** → **"Futures"** page to claim free testnet funds.

---

## Configuration

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your favourite editor
nano .env
```

Your `.env` should look like:

```env
BINANCE_API_KEY=abc123yourapikey
BINANCE_API_SECRET=xyz789yourapisecret
```

> ⚠️ **Never commit `.env` to version control.** The `.gitignore` should include `.env`.

---

## How to Run

```bash
python main.py
```

You will see the banner, a connectivity confirmation, and then the main menu:

```
[1] 🚀  Place Market BUY Order
[2] 📉  Place Market SELL Order
[3] 💼  Fetch Account Balance
[4] 💰  Fetch Symbol Price
[5] 📈  View Open Positions
[6] 📜  View Order History
[0] 🚪  Exit
```

Type a number and press **Enter** to execute the action.

---

## Example Output

### Startup

```
╔══════════════════════════════════════════════════════════╗
║        🤖  BINANCE FUTURES TESTNET TRADING BOT  🤖       ║
║                  USDT-M Perpetual Markets                ║
╚══════════════════════════════════════════════════════════╝

[10:23:01] INFO     Logger initialized → logs/trading_bot_2025-05-09.log
[10:23:01] INFO     BinanceClient initialised → Testnet
[10:23:01] INFO     ✅ Connected to Binance Futures Testnet successfully.
[10:23:01] INFO     ℹ️   Server time: 2025-05-09 10:23:01 UTC
```

### Placing a BUY Order

```
  ➤  Symbol (e.g. BTCUSDT) [BTCUSDT]: BTCUSDT
  ➤  Quantity (e.g. 0.01): 0.002
  ➤  Reduce-only position? (y/N) [N]: N

  Confirm: BUY 0.002 BTCUSDT (reduceOnly=False)
  ➤  Proceed? (y/N) [N]: y

  ╔══════════ ORDER CONFIRMED ══════════╗
  Order ID          : 4189371359
  Symbol            : BTCUSDT
  Side              : BUY
  Type              : MARKET
  Status            : FILLED
  Qty Ordered       : 0.002
  Qty Filled        : 0.002
  Avg Price         : 62345.10 USDT
  Time in Force     : GTC
  ╚═════════════════════════════════════╝
```

### Account Balance

```
  Asset      Balance            Available      Unrealised PnL
  ────────── ────────────────── ────────────── ──────────────────
  USDT         10000.0000         9875.3210         +12.4500
```

---

## Architecture

```
main.py
  └── initialise()
        ├── BinanceClient          ← app/client.py
        │     ├── UMFutures        ← binance-futures-connector SDK
        │     ├── @retry           ← app/utils.py
        │     └── logger           ← app/logger.py
        └── TradingManager         ← app/trading.py
              ├── place_order()
              ├── show_balance()
              ├── show_price()
              ├── show_positions()
              └── show_order_history()
```

---

## Error Handling & Retry

Every API call is wrapped with the `@retry` decorator:

- **3 attempts** before raising the final exception
- **Exponential back-off**: 2 s → 4 s → 8 s
- Retries on `ClientError`, `ServerError`, and network `Exception`

Validation errors (bad symbol, negative quantity, etc.) are caught *before*
any network call and shown directly to the user.

---

## Logging

| Where | What |
|---|---|
| Console | `INFO` and above, with ANSI colours |
| `logs/trading_bot_YYYY-MM-DD.log` | `DEBUG` and above, plain text |

Log files rotate at **5 MB** and keep **3 backups**.

Example log line:
```
[2025-05-09 10:23:05] [INFO    ] [client] ✅ Connected to Binance Futures Testnet successfully.
[2025-05-09 10:23:09] [INFO    ] [client] Order placed ✅  orderId=4189371359  status=FILLED
```

---

## .gitignore Recommendation

Add these to your `.gitignore`:

```
.env
logs/
__pycache__/
*.pyc
venv/
```

---

*Built with ❤️ using Python & Binance Futures Connector SDK*
