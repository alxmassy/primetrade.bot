"""
Unit tests for bot.validators — Pydantic v2 input validation.
"""

import pytest

from bot.validators import OrderInput, validate_order


# ======================================================================
# OrderInput model — valid cases
# ======================================================================


class TestOrderInputValid:
    """Happy-path tests for OrderInput model."""

    def test_market_order_minimal(self) -> None:
        order = OrderInput(symbol="btcusdt", side="BUY", order_type="MARKET", quantity=0.5)
        assert order.symbol == "BTCUSDT"  # uppercased
        assert order.side == "BUY"
        assert order.quantity == 0.5
        assert order.price is None

    def test_limit_order_with_price(self) -> None:
        order = OrderInput(
            symbol="ETHUSDT", side="SELL", order_type="LIMIT",
            quantity=1.0, price=3000.0,
        )
        assert order.order_type == "LIMIT"
        assert order.price == 3000.0

    def test_stop_market_order(self) -> None:
        order = OrderInput(
            symbol="BTCUSDT", side="BUY", order_type="STOP_MARKET",
            quantity=0.01, stop_price=80000.0,
        )
        assert order.stop_price == 80000.0

    def test_symbol_is_uppercased_and_stripped(self) -> None:
        order = OrderInput(symbol="  ethusdt  ", side="BUY", order_type="MARKET", quantity=1)
        assert order.symbol == "ETHUSDT"


# ======================================================================
# OrderInput model — invalid cases
# ======================================================================


class TestOrderInputInvalid:
    """Negative tests — should raise ValidationError."""

    def test_empty_symbol_rejected(self) -> None:
        with pytest.raises(Exception):
            OrderInput(symbol="", side="BUY", order_type="MARKET", quantity=1)

    def test_whitespace_only_symbol_rejected(self) -> None:
        with pytest.raises(Exception):
            OrderInput(symbol="   ", side="BUY", order_type="MARKET", quantity=1)

    def test_invalid_side_rejected(self) -> None:
        with pytest.raises(Exception):
            OrderInput(symbol="BTCUSDT", side="HOLD", order_type="MARKET", quantity=1)

    def test_invalid_order_type_rejected(self) -> None:
        with pytest.raises(Exception):
            OrderInput(symbol="BTCUSDT", side="BUY", order_type="FOK", quantity=1)

    def test_zero_quantity_rejected(self) -> None:
        with pytest.raises(Exception):
            OrderInput(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0)

    def test_negative_quantity_rejected(self) -> None:
        with pytest.raises(Exception):
            OrderInput(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=-1)

    def test_negative_price_rejected(self) -> None:
        with pytest.raises(Exception):
            OrderInput(
                symbol="BTCUSDT", side="BUY", order_type="LIMIT",
                quantity=1, price=-100,
            )

    def test_limit_without_price_rejected(self) -> None:
        with pytest.raises(Exception):
            OrderInput(symbol="BTCUSDT", side="BUY", order_type="LIMIT", quantity=1)

    def test_stop_market_without_stop_price_rejected(self) -> None:
        with pytest.raises(Exception):
            OrderInput(
                symbol="BTCUSDT", side="BUY", order_type="STOP_MARKET", quantity=1,
            )


# ======================================================================
# validate_order convenience function
# ======================================================================


class TestValidateOrder:
    """Tests for the validate_order wrapper function."""

    def test_valid_market_order_returns_model(self) -> None:
        result = validate_order("BTCUSDT", "BUY", "MARKET", 0.5)
        assert isinstance(result, OrderInput)
        assert result.symbol == "BTCUSDT"

    def test_invalid_order_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="validation failed"):
            validate_order("BTCUSDT", "BUY", "LIMIT", 0.5)
            # missing price for LIMIT

    def test_multiple_errors_listed(self) -> None:
        with pytest.raises(ValueError, match="validation failed"):
            validate_order("", "INVALID", "MARKET", -1)
