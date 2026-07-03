"""
Basic unit tests for the validation layer. Run with:
    python -m pytest tests/ -v
No network / API keys required.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from bot.validators import ValidationError, validate_order_params


def test_valid_market_order():
    params = validate_order_params("btcusdt", "buy", "market", "0.01")
    assert params == {
        "symbol": "BTCUSDT",
        "side": "BUY",
        "order_type": "MARKET",
        "quantity": 0.01,
        "price": None,
    }


def test_valid_limit_order():
    params = validate_order_params("ETHUSDT", "SELL", "LIMIT", "1.5", "3200")
    assert params["order_type"] == "LIMIT"
    assert params["price"] == 3200.0


def test_limit_order_requires_price():
    with pytest.raises(ValidationError):
        validate_order_params("BTCUSDT", "BUY", "LIMIT", "0.01")


def test_invalid_side():
    with pytest.raises(ValidationError):
        validate_order_params("BTCUSDT", "HOLD", "MARKET", "0.01")


def test_invalid_order_type():
    with pytest.raises(ValidationError):
        validate_order_params("BTCUSDT", "BUY", "STOP", "0.01")


def test_negative_quantity():
    with pytest.raises(ValidationError):
        validate_order_params("BTCUSDT", "BUY", "MARKET", "-1")


def test_non_numeric_quantity():
    with pytest.raises(ValidationError):
        validate_order_params("BTCUSDT", "BUY", "MARKET", "abc")


def test_invalid_symbol_format():
    with pytest.raises(ValidationError):
        validate_order_params("btc-usdt", "BUY", "MARKET", "0.01")
