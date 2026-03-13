from __future__ import annotations

import argparse
import logging
import os
import sys
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Optional, Tuple

from dotenv import load_dotenv

from bot.client import BinanceAPIError, BinanceClientError, BinanceFuturesClient
from bot.logging_config import configure_logging, log_event
from bot.orders import OrderRequest, OrderService
from bot.validators import InputValidationError, validate_order_inputs

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place USDT-M Futures orders on Binance Futures Testnet."
    )
    parser.add_argument("--symbol", required=True, help="Trading symbol, example: BTCUSDT")
    parser.add_argument("--side", required=True, help="Order side: BUY or SELL")
    parser.add_argument("--order-type", required=True, help="Order type: MARKET or LIMIT")
    parser.add_argument("--quantity", required=True, help="Order quantity, example: 0.001")
    parser.add_argument("--price", help="Order price, required for LIMIT orders")
    parser.add_argument("--api-key", help="Binance API key (or BINANCE_API_KEY env var)")
    parser.add_argument(
        "--api-secret",
        help="Binance API secret (or BINANCE_API_SECRET env var)",
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("BINANCE_BASE_URL", DEFAULT_BASE_URL),
        help=f"Binance base URL (default: {DEFAULT_BASE_URL})",
    )
    return parser


def resolve_credentials(args: argparse.Namespace) -> Tuple[str, str]:
    api_key = args.api_key or os.getenv("BINANCE_API_KEY")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET")

    if not api_key or not api_secret:
        raise InputValidationError(
            "API credentials are required. Provide --api-key/--api-secret or set "
            "BINANCE_API_KEY and BINANCE_API_SECRET."
        )

    return api_key, api_secret


def derive_avg_price(order_response: Dict[str, Any]) -> Optional[str]:
    avg_price = order_response.get("avgPrice")
    if avg_price not in (None, "", "0", "0.0", "0.00000"):
        return str(avg_price)

    executed_qty = order_response.get("executedQty")
    cum_quote = order_response.get("cumQuote")
    if executed_qty is None or cum_quote is None:
        return None

    try:
        qty = Decimal(str(executed_qty))
        quote = Decimal(str(cum_quote))
        if qty <= 0:
            return None
        return format(quote / qty, "f")
    except (InvalidOperation, ZeroDivisionError):
        return None


def print_order_request_summary(order: OrderRequest) -> None:
    print("Order Request Summary")
    print(f"- Symbol: {order.symbol}")
    print(f"- Side: {order.side}")
    print(f"- Type: {order.order_type}")
    print(f"- Quantity: {order.quantity}")
    if order.order_type == "LIMIT":
        print(f"- Price: {order.price}")
        print(f"- Time in Force: {order.time_in_force}")
    print()


def print_order_response(response: Dict[str, Any]) -> None:
    avg_price = derive_avg_price(response)

    print("Order Response Details")
    print(f"- orderId: {response.get('orderId', 'N/A')}")
    print(f"- status: {response.get('status', 'N/A')}")
    print(f"- executedQty: {response.get('executedQty', 'N/A')}")
    print(f"- avgPrice: {avg_price if avg_price is not None else 'N/A'}")


def main() -> int:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args()

    logger = configure_logging()

    try:
        symbol, side, order_type, quantity, price = validate_order_inputs(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
        api_key, api_secret = resolve_credentials(args)
    except InputValidationError as exc:
        print(f"Input validation failed: {exc}")
        log_event(logger, logging.ERROR, "input_validation_error", error=str(exc))
        return 2

    order = OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
    )

    print_order_request_summary(order)

    client = BinanceFuturesClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url=args.base_url,
        logger=logger,
    )
    order_service = OrderService(client)

    try:
        response = order_service.place_order(order)
    except BinanceAPIError as exc:
        print("Result: FAILURE")
        print(
            "Binance API error: "
            f"status={exc.status_code}, code={exc.error_code}, message={exc.message}"
        )
        log_event(
            logger,
            logging.ERROR,
            "order_failed_api",
            status_code=exc.status_code,
            error_code=exc.error_code,
            message=exc.message,
        )
        return 3
    except BinanceClientError as exc:
        print("Result: FAILURE")
        print(f"Client/network error: {exc}")
        log_event(logger, logging.ERROR, "order_failed_client", error=str(exc))
        return 4
    except Exception as exc:  # pragma: no cover
        print("Result: FAILURE")
        print(f"Unexpected error: {exc}")
        logger.exception("Unhandled exception while placing order")
        return 5

    print_order_response(response)
    print("Result: SUCCESS")

    log_event(
        logger,
        logging.INFO,
        "order_success",
        order_id=response.get("orderId"),
        status=response.get("status"),
        executed_qty=response.get("executedQty"),
        avg_price=derive_avg_price(response),
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
