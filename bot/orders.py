"""
Order management layer.

Builds parameter dicts for each order type and delegates to ``BinanceClient.place_order``.
"""

from typing import Any

from bot.client import BinanceClient
from bot.logging_config import get_logger

logger = get_logger(__name__)


class OrderManager:
    """High-level helper that constructs and places orders via ``BinanceClient``."""

    def __init__(self, client: BinanceClient) -> None:
        self.client = client

    def place_market_order(self, symbol: str, side: str, quantity: float) -> dict[str, Any]:
        """Place a MARKET order.

        Args:
            symbol: Trading pair, e.g. ``BTCUSDT``.
            side: ``BUY`` or ``SELL``.
            quantity: Order quantity.

        Returns:
            Parsed JSON response from Binance.
        """
        logger.info(
            "Placing MARKET %s order | symbol=%s qty=%s",
            side, symbol, quantity,
        )
        return self.client.place_order(
            symbol=symbol,
            side=side,
            type="MARKET",
            quantity=quantity,
        )

    def place_limit_order(
        self, symbol: str, side: str, quantity: float, price: float
    ) -> dict[str, Any]:
        """Place a LIMIT GTC order.

        Args:
            symbol: Trading pair.
            side: ``BUY`` or ``SELL``.
            quantity: Order quantity.
            price: Limit price.

        Returns:
            Parsed JSON response from Binance.
        """
        logger.info(
            "Placing LIMIT %s order | symbol=%s qty=%s price=%s",
            side, symbol, quantity, price,
        )
        return self.client.place_order(
            symbol=symbol,
            side=side,
            type="LIMIT",
            quantity=quantity,
            price=price,
            timeInForce="GTC",
        )

    def place_stop_market_order(
        self, symbol: str, side: str, quantity: float, stop_price: float
    ) -> dict[str, Any]:
        """Place a STOP_MARKET order.

        Args:
            symbol: Trading pair.
            side: ``BUY`` or ``SELL``.
            quantity: Order quantity.
            stop_price: Trigger price for the stop.

        Returns:
            Parsed JSON response from Binance.
        """
        logger.info(
            "Placing STOP_MARKET %s order | symbol=%s qty=%s stop_price=%s",
            side, symbol, quantity, stop_price,
        )
        return self.client.place_order(
            symbol=symbol,
            side=side,
            type="STOP_MARKET",
            quantity=quantity,
            stopPrice=stop_price,
        )
