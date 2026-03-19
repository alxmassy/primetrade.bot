"""
Pydantic v2 input validation for order parameters.

Provides the ``OrderInput`` model with cross-field validation and a
convenience ``validate_order`` function that translates Pydantic
``ValidationError`` into a clean ``ValueError``.
"""

from typing import Literal, Optional

from pydantic import BaseModel, field_validator, model_validator

from bot.logging_config import get_logger

logger = get_logger(__name__)


class OrderInput(BaseModel):
    """Validated order input parameters."""

    symbol: str
    side: Literal["BUY", "SELL"]
    order_type: Literal["MARKET", "LIMIT", "STOP_MARKET"]
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None

    # --- Field-level validators -------------------------------------------

    @field_validator("symbol")
    @classmethod
    def symbol_must_be_non_empty(cls, v: str) -> str:
        v = v.strip().upper()
        if not v:
            raise ValueError("symbol must not be empty")
        return v

    @field_validator("quantity")
    @classmethod
    def quantity_must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("quantity must be greater than 0")
        return v

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("price must be greater than 0")
        return v

    @field_validator("stop_price")
    @classmethod
    def stop_price_must_be_positive(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("stop_price must be greater than 0")
        return v

    # --- Cross-field validators -------------------------------------------

    @model_validator(mode="after")
    def check_conditional_fields(self) -> "OrderInput":
        if self.order_type == "LIMIT" and self.price is None:
            raise ValueError("Price is required for LIMIT orders")
        if self.order_type == "STOP_MARKET" and self.stop_price is None:
            raise ValueError("stop_price required for STOP_MARKET")
        return self


def validate_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> OrderInput:
    """Validate order parameters and return a validated ``OrderInput``.

    Raises:
        ValueError: With a user-friendly message listing all validation
            failures when the input is invalid.
    """
    try:
        return OrderInput(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except Exception as exc:
        # Pydantic v2 raises ValidationError; extract human-readable messages
        from pydantic import ValidationError

        if isinstance(exc, ValidationError):
            errors = exc.errors()
            messages = [
                f"  - {e['loc'][-1] if e['loc'] else 'input'}: {e['msg']}"
                for e in errors
            ]
            full_msg = "Order validation failed:\n" + "\n".join(messages)
            logger.error(full_msg)
            raise ValueError(full_msg) from exc
        raise
