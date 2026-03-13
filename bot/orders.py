from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceFuturesClient


def decimal_to_api_string(value: Decimal) -> str:
    """Convert Decimal into a Binance-compatible non-exponent string."""
    value_as_str = format(value, "f")
    if "." in value_as_str:
        value_as_str = value_as_str.rstrip("0").rstrip(".")
    return value_as_str


@dataclass(frozen=True)
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Optional[Decimal] = None
    time_in_force: str = "GTC"


class OrderService:
    """High-level order service that delegates API calls to the Binance client."""

    def __init__(self, client: BinanceFuturesClient) -> None:
        self.client = client

    def place_order(self, order: OrderRequest) -> Dict[str, Any]:
        quantity = decimal_to_api_string(order.quantity)
        price = decimal_to_api_string(order.price) if order.price is not None else None

        return self.client.place_order(
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=quantity,
            price=price,
            time_in_force=order.time_in_force,
        )
