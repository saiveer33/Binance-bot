"""
Order placement logic: ties together validation and the Binance client,
and formats a clean summary of the request/response for the CLI to print.
"""

import logging
from dataclasses import dataclass
from typing import Optional

from bot.client import BinanceClientError, FuturesTestnetClient
from bot.validators import ValidationError, validate_order_params

logger = logging.getLogger("trading_bot.orders")


@dataclass
class OrderResult:
    success: bool
    request: dict
    response: Optional[dict] = None
    error: Optional[str] = None

    def summary(self) -> str:
        lines = ["=" * 50, "ORDER REQUEST", "=" * 50]
        for key, value in self.request.items():
            lines.append(f"  {key:12}: {value}")

        lines.append("-" * 50)
        if self.success and self.response:
            lines.append("ORDER RESPONSE")
            lines.append("-" * 50)
            lines.append(f"  orderId     : {self.response.get('orderId')}")
            lines.append(f"  status      : {self.response.get('status')}")
            lines.append(f"  executedQty : {self.response.get('executedQty')}")
            avg_price = self.response.get("avgPrice")
            if avg_price is not None:
                lines.append(f"  avgPrice    : {avg_price}")
            lines.append("-" * 50)
            lines.append("RESULT: SUCCESS ✔")
        else:
            lines.append(f"RESULT: FAILED ✘")
            lines.append(f"  reason: {self.error}")
        lines.append("=" * 50)
        return "\n".join(lines)


def place_order(
    client: FuturesTestnetClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
) -> OrderResult:
    """
    Validate inputs, place the order via the client, and return a structured
    OrderResult. Never raises for expected failure modes (validation/API/
    network errors) - those are captured in OrderResult.error instead, so the
    CLI layer can handle presentation uniformly.
    """
    try:
        params = validate_order_params(symbol, side, order_type, quantity, price)
    except ValidationError as exc:
        logger.warning("Validation failed: %s", exc)
        request_preview = {
            "symbol": symbol, "side": side, "type": order_type,
            "quantity": quantity, "price": price,
        }
        return OrderResult(success=False, request=request_preview, error=str(exc))

    request = {
        "symbol": params["symbol"],
        "side": params["side"],
        "type": params["order_type"],
        "quantity": params["quantity"],
    }
    if params["order_type"] == "LIMIT":
        request["price"] = params["price"]

    try:
        response = client.create_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
        )
        return OrderResult(success=True, request=request, response=response)
    except BinanceClientError as exc:
        logger.error("Order placement failed: %s", exc)
        return OrderResult(success=False, request=request, error=str(exc))
