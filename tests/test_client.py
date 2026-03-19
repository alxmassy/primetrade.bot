"""
Unit tests for bot.client — HMAC signing and request construction.

These tests verify the signing logic without hitting the real API.
"""

import hashlib
import hmac
from typing import Any
from unittest.mock import MagicMock, patch
from urllib.parse import urlencode

import pytest

from bot.client import BinanceAPIError, BinanceClient


@pytest.fixture
def client() -> BinanceClient:
    """Return a BinanceClient configured for the testnet."""
    return BinanceClient(
        api_key="test_api_key",
        api_secret="test_api_secret",
        base_url="https://testnet.binancefuture.com",
    )


# ======================================================================
# Signing logic
# ======================================================================


class TestSigning:
    """Verify HMAC-SHA256 signature generation."""

    def test_sign_adds_timestamp_and_signature(self, client: BinanceClient) -> None:
        params: dict[str, Any] = {"symbol": "BTCUSDT", "side": "BUY"}
        signed = client._sign(params)

        assert "timestamp" in signed
        assert "signature" in signed
        assert isinstance(signed["timestamp"], int)

    def test_sign_does_not_mutate_original(self, client: BinanceClient) -> None:
        original: dict[str, Any] = {"symbol": "BTCUSDT"}
        _ = client._sign(original)

        assert "timestamp" not in original
        assert "signature" not in original

    def test_signature_is_valid_hmac_sha256(self, client: BinanceClient) -> None:
        params: dict[str, Any] = {"symbol": "BTCUSDT", "side": "BUY"}
        signed = client._sign(params)

        # Reconstruct expected signature
        query_without_sig = {k: v for k, v in signed.items() if k != "signature"}
        expected = hmac.new(
            b"test_api_secret",
            urlencode(query_without_sig).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        assert signed["signature"] == expected

    def test_headers_contain_api_key(self, client: BinanceClient) -> None:
        headers = client._get_headers()
        assert headers["X-MBX-APIKEY"] == "test_api_key"


# ======================================================================
# Param redaction
# ======================================================================


class TestRedaction:
    """Ensure sensitive data is never logged."""

    def test_signature_is_redacted(self, client: BinanceClient) -> None:
        params = {"symbol": "BTCUSDT", "signature": "abc123secret"}
        redacted = client._redact_params(params)

        assert redacted["signature"] == "***REDACTED***"
        assert redacted["symbol"] == "BTCUSDT"

    def test_params_without_signature_unchanged(self, client: BinanceClient) -> None:
        params = {"symbol": "BTCUSDT", "side": "BUY"}
        redacted = client._redact_params(params)
        assert redacted == params


# ======================================================================
# API error handling
# ======================================================================


class TestBinanceAPIError:
    """Verify custom exception carries code + msg."""

    def test_error_attributes(self) -> None:
        err = BinanceAPIError(code=-1121, msg="Invalid symbol.")
        assert err.code == -1121
        assert err.msg == "Invalid symbol."
        assert "-1121" in str(err)

    @patch("bot.client.requests.Session.post")
    def test_place_order_raises_on_4xx(
        self, mock_post: MagicMock, client: BinanceClient
    ) -> None:
        mock_response = MagicMock()
        mock_response.ok = False
        mock_response.status_code = 400
        mock_response.json.return_value = {"code": -1121, "msg": "Invalid symbol."}
        mock_response.text = '{"code":-1121,"msg":"Invalid symbol."}'
        mock_post.return_value = mock_response

        with pytest.raises(BinanceAPIError) as exc_info:
            client.place_order(symbol="INVALID", side="BUY", type="MARKET", quantity=1)

        assert exc_info.value.code == -1121

    @patch("bot.client.requests.Session.post")
    def test_place_order_success(
        self, mock_post: MagicMock, client: BinanceClient
    ) -> None:
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 12345, "status": "NEW"}
        mock_response.text = '{"orderId":12345,"status":"NEW"}'
        mock_post.return_value = mock_response

        result = client.place_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.001)

        assert result["orderId"] == 12345
        assert result["status"] == "NEW"
