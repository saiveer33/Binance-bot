"""
Thin wrapper around the Binance Futures Testnet REST API.

Uses python-binance's Client under the hood but keeps all Binance-specific
details (auth, base URL, error unwrapping) isolated from the rest of the
app, so `orders.py` and `cli.py` never talk to python-binance directly.
"""

import logging
from typing import Optional

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException, BinanceRequestException

logger = logging.getLogger("trading_bot.client")

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised for any failure talking to the Binance Futures Testnet API."""


class FuturesTestnetClient:
    """
    Wrapper around python-binance's Client, pinned to the USDT-M Futures
    Testnet base URL, with request/response/error logging built in.
    """

    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise BinanceClientError(
                "Missing API credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET "
                "(env vars or .env file) using your Futures Testnet keys."
            )

        # ping=False: python-binance's Client() otherwise pings the SPOT
        # production API on construction, which we don't want here. We do
        # our own futures testnet ping in `ping()` below instead.
        self._client = Client(api_key, api_secret, ping=False)
        # Redirect REST calls to the Futures Testnet endpoint.
        self._client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"
        logger.debug("Initialized FuturesTestnetClient against %s", FUTURES_TESTNET_BASE_URL)

    def ping(self) -> bool:
        """Basic connectivity/auth check against the futures testnet."""
        try:
            logger.debug("REQUEST futures_ping -> %s", FUTURES_TESTNET_BASE_URL)
            self._client.futures_ping()
            account = self._client.futures_account()
            logger.debug("RESPONSE futures_account: totalWalletBalance=%s",
                         account.get("totalWalletBalance"))
            return True
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("Ping/auth check failed: %s", exc)
            raise BinanceClientError(f"Could not connect/authenticate: {exc}") from exc

    def create_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """
        Place a MARKET or LIMIT order on Futures Testnet.

        Logs the outgoing request and the raw response (or error) so the
        interaction is fully auditable in the log file.
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force

        logger.info("REQUEST futures_create_order: %s", params)

        try:
            response = self._client.futures_create_order(**params)
            logger.info("RESPONSE futures_create_order: %s", response)
            return response
        except BinanceOrderException as exc:
            logger.error("Order rejected by Binance: %s", exc)
            raise BinanceClientError(f"Order rejected: {exc}") from exc
        except BinanceAPIException as exc:
            logger.error("Binance API error: %s", exc)
            raise BinanceClientError(f"API error ({exc.status_code}): {exc.message}") from exc
        except BinanceRequestException as exc:
            logger.error("Network/request error calling Binance: %s", exc)
            raise BinanceClientError(f"Network error: {exc}") from exc
        except Exception as exc:  # noqa: BLE001 - surface anything unexpected, logged with context
            logger.exception("Unexpected error placing order")
            raise BinanceClientError(f"Unexpected error: {exc}") from exc

    def get_order_status(self, symbol: str, order_id: int) -> dict:
        """Fetch the latest status of a previously placed order."""
        logger.info("REQUEST futures_get_order: symbol=%s orderId=%s", symbol, order_id)
        try:
            response = self._client.futures_get_order(symbol=symbol, orderId=order_id)
            logger.info("RESPONSE futures_get_order: %s", response)
            return response
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("Error fetching order status: %s", exc)
            raise BinanceClientError(f"Could not fetch order status: {exc}") from exc
