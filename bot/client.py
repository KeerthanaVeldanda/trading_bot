from __future__ import annotations

import hashlib
import hmac
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from requests import Response

from .logging_config import log_event


class BinanceAPIError(Exception):
    """Raised for API responses with error status codes."""

    def __init__(self, status_code: int, error_code: Optional[int], message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


class BinanceClientError(Exception):
    """Raised for local or network failures while calling Binance."""


@dataclass
class BinanceFuturesClient:
    api_key: str
    api_secret: str
    base_url: str = "https://testnet.binancefuture.com"
    timeout: int = 15
    logger: Optional[logging.Logger] = None
    session: requests.Session = field(default_factory=requests.Session)

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        if self.logger is None:
            self.logger = logging.getLogger("trading_bot.client")
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _sign_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        signed_params = dict(params)
        signed_params["timestamp"] = int(time.time() * 1000)

        query_string = urlencode(signed_params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed_params["signature"] = signature
        return signed_params

    def _parse_response(self, response: Response) -> Dict[str, Any]:
        try:
            payload: Any = response.json()
        except ValueError:
            payload = {"raw": response.text}

        log_event(
            self.logger,
            logging.INFO,
            "api_response",
            status_code=response.status_code,
            body=payload,
        )

        if response.status_code >= 400:
            error_code: Optional[int] = None
            message = response.text

            if isinstance(payload, dict):
                error_code = payload.get("code")
                message = payload.get("msg", message)

            raise BinanceAPIError(
                status_code=response.status_code,
                error_code=error_code,
                message=message,
            )

        if isinstance(payload, dict) and "raw" in payload:
            raise BinanceClientError(
                "Unexpected non-JSON response from Binance API. "
                "Verify BINANCE_BASE_URL points to the Futures Testnet endpoint."
            )

        if not isinstance(payload, dict):
            raise BinanceClientError("Unexpected response format from Binance API.")

        return payload

    def _send_signed_request(
        self,
        method: str,
        path: str,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        signed_params = self._sign_params(params)
        logged_params = {k: v for k, v in signed_params.items() if k != "signature"}

        log_event(
            self.logger,
            logging.INFO,
            "api_request",
            method=method.upper(),
            url=url,
            params=logged_params,
        )

        try:
            response = self.session.request(
                method=method.upper(),
                url=url,
                params=signed_params,
                timeout=self.timeout,
            )
        except requests.exceptions.Timeout as exc:
            log_event(self.logger, logging.ERROR, "network_timeout", url=url)
            raise BinanceClientError(
                "Request timed out while calling Binance Futures API."
            ) from exc
        except requests.exceptions.ConnectionError as exc:
            log_event(self.logger, logging.ERROR, "network_connection_error", url=url)
            raise BinanceClientError(
                "Network connection error while calling Binance Futures API."
            ) from exc
        except requests.exceptions.RequestException as exc:
            log_event(
                self.logger,
                logging.ERROR,
                "network_request_exception",
                url=url,
                error=str(exc),
            )
            raise BinanceClientError(
                "Unexpected network error while calling Binance Futures API."
            ) from exc

        return self._parse_response(response)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "newOrderRespType": "RESULT",
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force

        return self._send_signed_request("POST", "/fapi/v1/order", params)
