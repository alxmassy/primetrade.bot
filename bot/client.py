"""
Binance Futures Testnet API client.

Handles HMAC-SHA256 request signing, order placement, exchange info retrieval,
and account information. Includes retry with exponential backoff for transient
failures (429 rate-limit, 5xx server errors, network timeouts).
"""

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from bot.logging_config import get_logger

logger = get_logger(__name__)

# Retry config — handles 429 (rate limit) and 5xx (server errors)
MAX_RETRIES = 3
BACKOFF_FACTOR = 0.5  # 0.5s, 1s, 2s
RETRY_STATUS_CODES = (429, 500, 502, 503, 504)


class BinanceAPIError(Exception):
    """Custom exception for Binance API error responses (4xx / 5xx with JSON body)."""

    def __init__(self, code: int, msg: str) -> None:
        self.code = code
        self.msg = msg
        super().__init__(f"Binance API Error {code}: {msg}")


class BinanceClient:
    """Low-level wrapper around the Binance Futures Testnet REST API.

    Features:
        - HMAC-SHA256 request signing
        - Automatic retry with exponential backoff on 429/5xx
        - Structured logging with secret redaction
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = self._build_session()

    @staticmethod
    def _build_session() -> requests.Session:
        """Build a requests Session with retry/backoff configured."""
        session = requests.Session()
        retry_strategy = Retry(
            total=MAX_RETRIES,
            backoff_factor=BACKOFF_FACTOR,
            status_forcelist=list(RETRY_STATUS_CODES),
            allowed_methods=["GET", "POST", "PUT", "DELETE"],
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        """Add ``timestamp`` and HMAC-SHA256 ``signature`` to *params*.

        Returns a **new** dict so the caller's original dict is not mutated.
        """
        signed = dict(params)
        signed["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(signed)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed["signature"] = signature
        return signed

    def _get_headers(self) -> dict[str, str]:
        return {"X-MBX-APIKEY": self.api_key}

    @staticmethod
    def _redact_params(params: dict[str, Any]) -> dict[str, Any]:
        """Return a copy of *params* with sensitive fields masked."""
        redacted = dict(params)
        if "signature" in redacted:
            redacted["signature"] = "***REDACTED***"
        return redacted

    def _handle_response(self, response: requests.Response) -> dict[str, Any]:
        """Check response status and return parsed JSON or raise."""
        logger.debug("Response status: %s", response.status_code)
        logger.debug("Response body:   %s", response.text)

        if not response.ok:
            try:
                body = response.json()
                code = body.get("code", response.status_code)
                msg = body.get("msg", response.text)
            except ValueError:
                code = response.status_code
                msg = response.text
            logger.error("Binance API error — code=%s msg=%s", code, msg)
            raise BinanceAPIError(code=code, msg=msg)

        return response.json()

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def place_order(self, **kwargs: Any) -> dict[str, Any]:
        """Place an order via ``POST /fapi/v1/order``.

        All keyword arguments are forwarded as request parameters.

        Returns:
            Parsed JSON response on success.

        Raises:
            BinanceAPIError: On a 4xx/5xx response that contains a Binance
                error payload (``code`` + ``msg``).
            ConnectionError: On network-level failures.
        """
        url = f"{self.base_url}/fapi/v1/order"
        signed_params = self._sign(kwargs)

        logger.debug("Request params (pre-sign): %s", self._redact_params(kwargs))
        logger.debug("Request params (signed):   %s", self._redact_params(signed_params))

        try:
            response = self.session.post(
                url, params=signed_params, headers=self._get_headers(), timeout=30
            )
        except requests.exceptions.RequestException as exc:
            logger.error("Network failure while placing order: %s", exc)
            raise ConnectionError(
                f"Failed to connect to Binance API: {exc}"
            ) from exc

        return self._handle_response(response)

    def get_exchange_info(self) -> dict[str, Any]:
        """Fetch exchange info via ``GET /fapi/v1/exchangeInfo``.

        Returns:
            Parsed JSON response.

        Raises:
            ConnectionError: On network-level failures.
        """
        url = f"{self.base_url}/fapi/v1/exchangeInfo"

        try:
            response = self.session.get(url, timeout=30)
        except requests.exceptions.RequestException as exc:
            logger.error("Network failure fetching exchange info: %s", exc)
            raise ConnectionError(
                f"Failed to connect to Binance API: {exc}"
            ) from exc

        logger.debug("exchangeInfo response status: %s", response.status_code)
        return response.json()

    def get_account(self) -> dict[str, Any]:
        """Fetch account info via ``GET /fapi/v2/account``.

        Returns:
            Parsed JSON with balances, positions, and account details.

        Raises:
            BinanceAPIError: On API-level errors.
            ConnectionError: On network-level failures.
        """
        url = f"{self.base_url}/fapi/v2/account"
        signed_params = self._sign({})

        logger.debug("Fetching account info")

        try:
            response = self.session.get(
                url, params=signed_params, headers=self._get_headers(), timeout=30
            )
        except requests.exceptions.RequestException as exc:
            logger.error("Network failure fetching account info: %s", exc)
            raise ConnectionError(
                f"Failed to connect to Binance API: {exc}"
            ) from exc

        return self._handle_response(response)
