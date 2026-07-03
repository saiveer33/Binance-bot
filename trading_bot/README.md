# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application for placing MARKET and LIMIT
orders on Binance USDT-M Futures Testnet, with input validation, logging,
and clean error handling.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Binance Futures Testnet client wrapper (API layer)
    orders.py           # order placement logic (business/validation layer)
    validators.py        # input validation, framework-agnostic
    logging_config.py    # logging setup (console + rotating file)
  tests/
    test_validators.py   # unit tests for validation (no network required)
  cli.py                 # CLI entry point (argparse)
  logs/
    trading_bot.log       # generated at runtime
  requirements.txt
  .env.example
  README.md
```

The API layer (`client.py`) and CLI layer (`cli.py`) are fully separated —
`orders.py` is the only module that talks to both, so the client could be
swapped (e.g. for direct REST calls) without touching the CLI.

## 1. Setup

### 1.1 Create a Binance Futures Testnet account & API keys

1. Go to https://testnet.binancefuture.com
2. Log in with a GitHub account (this is how the testnet authenticates).
3. Once logged in, go to **API Key** management on the testnet site and
   generate an API Key + Secret.
4. Note: testnet balances/keys are separate from your real Binance account
   and reset periodically — this is expected.

### 1.2 Install dependencies

```bash
cd trading_bot
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 1.3 Configure credentials

```bash
cp .env.example .env
```

Edit `.env`:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

The CLI loads `.env` automatically via `python-dotenv`. You can also export
the variables directly in your shell instead of using a `.env` file.

## 2. Running the Bot

### Market order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Limit order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

### CLI arguments

| Flag         | Required           | Description                          |
|--------------|---------------------|---------------------------------------|
| `--symbol`   | yes                 | Trading pair, e.g. `BTCUSDT`          |
| `--side`     | yes                 | `BUY` or `SELL`                       |
| `--type`     | yes                 | `MARKET` or `LIMIT`                   |
| `--quantity` | yes                 | Order quantity (positive number)      |
| `--price`    | required for LIMIT  | Limit price (positive number)         |

Invalid input (bad symbol format, unsupported side/type, non-numeric or
non-positive quantity/price, missing price on a LIMIT order) is rejected
**before** any API call is made, with a clear error message.

### Example output

```
==================================================
ORDER REQUEST
==================================================
  symbol      : BTCUSDT
  side        : BUY
  type        : MARKET
  quantity    : 0.01
--------------------------------------------------
ORDER RESPONSE
--------------------------------------------------
  orderId     : 3457812345
  status      : FILLED
  executedQty : 0.01
  avgPrice    : 65123.40
--------------------------------------------------
RESULT: SUCCESS ✔
==================================================
```

On failure (validation, API rejection, or network error), the same request
block is printed followed by `RESULT: FAILED ✘` and the reason.

## 3. Logging

Every request/response/error is logged to `logs/trading_bot.log`
(rotating, 1MB x 3 backups) at DEBUG level, plus a concise summary on the
console at INFO level. Each order run produces log lines such as:

```
2026-07-03 13:09:05 | INFO | trading_bot.client | REQUEST futures_create_order: {...}
2026-07-03 13:09:05 | INFO | trading_bot.client | RESPONSE futures_create_order: {...}
```

or, on error:

```
2026-07-03 13:09:05 | ERROR | trading_bot.client | Binance API error: ...
2026-07-03 13:09:05 | ERROR | trading_bot.orders | Order placement failed: ...
```

The `logs/` folder in this submission includes a sample log from a real
MARKET order and a real LIMIT order placed on the testnet.

## 4. Error Handling

- **Input validation** (`bot/validators.py`): symbol format, side, order
  type, quantity/price positivity, price required for LIMIT — all raise a
  `ValidationError` caught by `orders.py` before any network call.
- **API errors** (`bot/client.py`): Binance order rejections
  (`BinanceOrderException`), general API errors (`BinanceAPIException`,
  e.g. insufficient balance, invalid symbol on the exchange) are caught and
  re-raised as a single `BinanceClientError` with a readable message.
- **Network errors** (`BinanceRequestException` / connectivity issues) are
  caught the same way, so a dropped connection never crashes the CLI —
  it's reported as a failed order with `RESULT: FAILED ✘`.
- Missing/empty API credentials are detected at startup with a clear
  message instead of a raw exception trace.

## 5. Testing

Validation logic is unit-tested independent of the network:

```bash
python -m pytest tests/ -v
```

## 6. Assumptions

- Only USDT-M Futures Testnet is targeted (`https://testnet.binancefuture.com`),
  not Coin-M or Spot testnet.
- Only MARKET and LIMIT order types are required by the core task; LIMIT
  orders use `timeInForce=GTC` (Good-Till-Cancelled) by default.
- The bot is a one-shot CLI (place one order per invocation) rather than a
  long-running process — this matches the "accept input via CLI" requirement.
- API credentials are read from environment variables / `.env`, not passed
  as CLI flags, to avoid leaking secrets into shell history.
- `python-binance>=1.0.29` is required because the wrapper relies on the
  `ping=False` constructor option (introduced in that range) to avoid the
  library's default startup ping hitting the production Spot API instead
  of the Futures Testnet.

## 7. Bonus (optional, not implemented by default)

The structure is built to make a bonus order type (e.g. Stop-Limit) a small
addition: extend `VALID_ORDER_TYPES` and `validate_price` in
`validators.py`, add the corresponding branch in `client.create_order`, and
no changes are needed to the CLI layer.
