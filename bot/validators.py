from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Optional, Tuple

ALLOWED_SIDES = {"BUY", "SELL"}
ALLOWED_ORDER_TYPES = {"MARKET", "LIMIT"}
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


class InputValidationError(ValueError):
    """Raised when CLI input is invalid."""


def _normalize_upper(value: str, field_name: str) -> str:
    cleaned = value.strip().upper()
    if not cleaned:
        raise InputValidationError(f"{field_name} is required.")
    return cleaned


def _parse_positive_decimal(value: str, field_name: str) -> Decimal:
    if value is None:
        raise InputValidationError(f"{field_name} is required.")

    try:
        parsed = Decimal(value)
    except (InvalidOperation, TypeError) as exc:
        raise InputValidationError(f"{field_name} must be a valid number.") from exc

    if parsed <= 0:
        raise InputValidationError(f"{field_name} must be greater than 0.")

    return parsed


def validate_order_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str],
) -> Tuple[str, str, str, Decimal, Optional[Decimal]]:
    """Validate and normalize order input values from CLI."""
    normalized_symbol = _normalize_upper(symbol, "symbol")
    if not SYMBOL_PATTERN.fullmatch(normalized_symbol):
        raise InputValidationError(
            "symbol must be uppercase alphanumeric (example: BTCUSDT)."
        )

    normalized_side = _normalize_upper(side, "side")
    if normalized_side not in ALLOWED_SIDES:
        raise InputValidationError("side must be BUY or SELL.")

    normalized_order_type = _normalize_upper(order_type, "order type")
    if normalized_order_type not in ALLOWED_ORDER_TYPES:
        raise InputValidationError("order type must be MARKET or LIMIT.")

    parsed_quantity = _parse_positive_decimal(quantity, "quantity")
    parsed_price: Optional[Decimal] = None

    if normalized_order_type == "LIMIT":
        parsed_price = _parse_positive_decimal(price, "price")
    elif price is not None:
        raise InputValidationError("price is only allowed when order type is LIMIT.")

    return (
        normalized_symbol,
        normalized_side,
        normalized_order_type,
        parsed_quantity,
        parsed_price,
    )
