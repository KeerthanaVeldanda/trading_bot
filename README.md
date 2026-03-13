# Binance Futures Testnet Trading Bot

A simplified Python CLI trading bot that places **USDT-M Futures** orders on Binance Futures Testnet.

## Features

- Places `MARKET` and `LIMIT` orders on Binance Futures Testnet
- Supports both sides: `BUY` and `SELL`
- CLI input handling with validation and clear error messages
- Structured code split by responsibilities:
  - API client layer
  - order service layer
  - validation layer
  - CLI command layer
- Structured logging of API requests, responses, and failures
- Exception handling for:
  - invalid user input
  - API errors from Binance
  - network/request failures

## Project Structure

```text
trading_bot/
  bot/
    __init__.py
    client.py
    orders.py
    validators.py
    logging_config.py
  logs/
    sample_market_order.log
    sample_limit_order.log
  cli.py
  requirements.txt
  .env.example
  .gitignore
  README.md
```

## Setup

1. Create and activate a Binance Futures Testnet account.
2. Generate Testnet API credentials.
3. Clone this project and install dependencies.

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

4. Create a `.env` file from `.env.example` and fill your credentials.

```env
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
BINANCE_BASE_URL=https://testnet.binancefuture.com
```

## How To Run

### MARKET order example

```bash
python cli.py --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.001
```

### LIMIT order example

```bash
python cli.py --symbol BTCUSDT --side SELL --order-type LIMIT --quantity 0.001 --price 90000
```

You can also pass credentials explicitly:

```bash
python cli.py --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.001 --api-key <KEY> --api-secret <SECRET>
```

## Output

The CLI prints:

- order request summary
- order response details (`orderId`, `status`, `executedQty`, `avgPrice` when available)
- final success/failure result

## Logging

Runtime logs are written to:

- `logs/trading_bot.log`

Included sample artifacts:

- `logs/sample_market_order.log`
- `logs/sample_limit_order.log`

## Assumptions

- This bot targets Binance **USDT-M Futures Testnet** only.
- API keys have permissions required to place futures orders.
- Symbol precision and min-notional constraints are enforced by Binance; errors are surfaced to the user if violated.
