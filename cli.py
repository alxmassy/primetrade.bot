"""
CLI entry point for the Binance Futures Testnet trading bot.

Usage:
    python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --dry-run
    python cli.py account-info
"""

import os
import traceback
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import get_logger
from bot.orders import OrderManager
from bot.validators import validate_order

logger = get_logger(__name__)
console = Console()

BASE_URL = "https://testnet.binancefuture.com"

app = typer.Typer(
    name="trading-bot",
    add_completion=False,
)


@app.callback()
def main() -> None:
    """Binance Futures Testnet Trading Bot — place orders via CLI."""


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------


def _load_credentials() -> tuple[str, str]:
    """Load API credentials from .env. Exits with error panel if missing."""
    load_dotenv()
    api_key: Optional[str] = os.getenv("BINANCE_API_KEY")
    api_secret: Optional[str] = os.getenv("BINANCE_API_SECRET")

    if not api_key or not api_secret:
        console.print(
            Panel(
                "[bold red]Missing API credentials.[/]\n"
                "Set BINANCE_API_KEY and BINANCE_API_SECRET in your .env file.",
                title="Configuration Error",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)

    return api_key, api_secret


def _build_summary_table(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float],
    stop_price: Optional[float],
    dry_run: bool = False,
) -> Table:
    """Build a Rich table summarising the order request."""
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Field", style="bold cyan")
    table.add_column("Value")
    table.add_row("Symbol", symbol)
    table.add_row("Side", side)
    table.add_row("Type", order_type)
    table.add_row("Quantity", str(quantity))
    table.add_row("Price", str(price) if price is not None else "—")
    table.add_row("Stop Price", str(stop_price) if stop_price is not None else "—")
    if dry_run:
        table.add_row("Mode", "[bold yellow]DRY RUN[/bold yellow]")
    return table


def _build_result_table(data: dict) -> Table:
    """Build a Rich table showing order execution results."""
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Field", style="bold green")
    table.add_column("Value")
    table.add_row("Order ID", str(data.get("orderId", "—")))
    table.add_row("Symbol", str(data.get("symbol", "—")))
    table.add_row("Status", str(data.get("status", "—")))
    table.add_row("Executed Qty", str(data.get("executedQty", "—")))
    table.add_row("Avg Price", str(data.get("avgPrice", "N/A")))
    table.add_row("Cum Quote", str(data.get("cumQuote", "—")))
    return table


# ----------------------------------------------------------------------
# Commands
# ----------------------------------------------------------------------


@app.command("place-order")
def place_order(
    symbol: str = typer.Option(..., "--symbol", help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    order_type: str = typer.Option(..., "--type", help="MARKET, LIMIT, or STOP_MARKET"),
    quantity: float = typer.Option(..., "--quantity", help="Order quantity"),
    price: Optional[float] = typer.Option(None, "--price", help="Limit price (required for LIMIT orders)"),
    stop_price: Optional[float] = typer.Option(None, "--stop-price", help="Stop price (required for STOP_MARKET orders)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate and preview the order without sending it"),
) -> None:
    """Place an order on Binance Futures Testnet."""

    # --- Show order summary -----------------------------------------------
    summary_table = _build_summary_table(symbol, side, order_type, quantity, price, stop_price, dry_run)
    console.print(Panel(summary_table, title="Order Request Summary", border_style="cyan"))

    # --- Validate inputs --------------------------------------------------
    try:
        validate_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValueError as exc:
        console.print(Panel(f"[bold red]{exc}[/]", title="Validation Error", border_style="red"))
        raise typer.Exit(code=1)

    # --- Dry run: stop here -----------------------------------------------
    if dry_run:
        console.print(
            Panel(
                "[bold yellow]Dry run complete.[/]\n"
                "Validation passed. No order was sent to the exchange.",
                title="Dry Run ✓",
                border_style="yellow",
            )
        )
        raise typer.Exit(code=0)

    # --- Load credentials & place order -----------------------------------
    api_key, api_secret = _load_credentials()
    client = BinanceClient(api_key=api_key, api_secret=api_secret, base_url=BASE_URL)
    manager = OrderManager(client)

    try:
        if order_type == "MARKET":
            result = manager.place_market_order(symbol=symbol, side=side, quantity=quantity)
        elif order_type == "LIMIT":
            assert price is not None  # guaranteed by validator
            result = manager.place_limit_order(symbol=symbol, side=side, quantity=quantity, price=price)
        elif order_type == "STOP_MARKET":
            assert stop_price is not None  # guaranteed by validator
            result = manager.place_stop_market_order(symbol=symbol, side=side, quantity=quantity, stop_price=stop_price)
        else:
            console.print(Panel(f"[bold red]Unknown order type: {order_type}[/]", title="Error", border_style="red"))
            raise typer.Exit(code=1)

    except BinanceAPIError as exc:
        console.print(
            Panel(
                f"[bold red]Code:[/] {exc.code}\n[bold red]Message:[/] {exc.msg}",
                title="API Error",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)

    except ConnectionError as exc:
        console.print(
            Panel(f"[bold red]{exc}[/]", title="Network Error", border_style="red")
        )
        raise typer.Exit(code=1)

    except Exception as exc:
        logger.error("Unexpected error: %s\n%s", exc, traceback.format_exc())
        console.print(
            Panel(
                f"[bold red]{exc}[/]\nFull traceback has been written to the log file.",
                title="Unexpected Error",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)

    # --- Success output ---------------------------------------------------
    result_table = _build_result_table(result)
    console.print(Panel(result_table, title="Order Placed Successfully ✓", border_style="green"))


@app.command("account-info")
def account_info() -> None:
    """Show Binance Futures Testnet account balances and open positions."""

    api_key, api_secret = _load_credentials()
    client = BinanceClient(api_key=api_key, api_secret=api_secret, base_url=BASE_URL)

    try:
        data = client.get_account()
    except BinanceAPIError as exc:
        console.print(
            Panel(
                f"[bold red]Code:[/] {exc.code}\n[bold red]Message:[/] {exc.msg}",
                title="API Error",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)
    except ConnectionError as exc:
        console.print(
            Panel(f"[bold red]{exc}[/]", title="Network Error", border_style="red")
        )
        raise typer.Exit(code=1)

    # --- Balances table ---------------------------------------------------
    balance_table = Table(title="USDT-M Wallet Balances", show_lines=True)
    balance_table.add_column("Asset", style="bold cyan")
    balance_table.add_column("Wallet Balance", justify="right")
    balance_table.add_column("Available", justify="right")
    balance_table.add_column("Unrealized PnL", justify="right")

    for asset in data.get("assets", []):
        wallet = float(asset.get("walletBalance", 0))
        if wallet == 0:
            continue
        balance_table.add_row(
            asset["asset"],
            asset.get("walletBalance", "0"),
            asset.get("availableBalance", "0"),
            asset.get("unrealizedProfit", "0"),
        )

    console.print(balance_table)

    # --- Open positions table ---------------------------------------------
    positions = [
        p for p in data.get("positions", [])
        if float(p.get("positionAmt", 0)) != 0
    ]

    if positions:
        pos_table = Table(title="Open Positions", show_lines=True)
        pos_table.add_column("Symbol", style="bold cyan")
        pos_table.add_column("Side", style="bold")
        pos_table.add_column("Size", justify="right")
        pos_table.add_column("Entry Price", justify="right")
        pos_table.add_column("Unrealized PnL", justify="right")
        pos_table.add_column("Leverage", justify="right")

        for pos in positions:
            amt = float(pos.get("positionAmt", 0))
            side = "LONG" if amt > 0 else "SHORT"
            pos_table.add_row(
                pos["symbol"],
                f"[green]{side}[/green]" if side == "LONG" else f"[red]{side}[/red]",
                str(abs(amt)),
                pos.get("entryPrice", "—"),
                pos.get("unrealizedProfit", "—"),
                pos.get("leverage", "—"),
            )

        console.print(pos_table)
    else:
        console.print(Panel("[dim]No open positions[/dim]", border_style="dim"))


if __name__ == "__main__":
    app()
