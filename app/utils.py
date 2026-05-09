# app/utils.py
# Utility functions: input validation, retry decorator, display helpers

import time
import functools
from typing import Any, Callable, Optional
from app.logger import logger, Colors


# ---------------------------------------------------------------------------
# Retry Decorator
# ---------------------------------------------------------------------------

def retry(
    max_attempts: int = 3,
    delay_seconds: float = 2.0,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,),
):
    """
    Decorator that retries a function on failure with exponential backoff.

    Args:
        max_attempts   : Total number of attempts (including the first)
        delay_seconds  : Initial wait time between retries (seconds)
        backoff_factor : Multiplier applied to delay after each failure
        exceptions     : Exception types that trigger a retry

    Usage:
        @retry(max_attempts=3, delay_seconds=1.5)
        def call_api(): ...
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            delay = delay_seconds
            last_exception: Optional[Exception] = None

            for attempt in range(1, max_attempts + 1):
                try:
                    result = func(*args, **kwargs)
                    if attempt > 1:
                        logger.info(f"✅ '{func.__name__}' succeeded on attempt {attempt}")
                    return result

                except exceptions as exc:
                    last_exception = exc
                    if attempt < max_attempts:
                        logger.warning(
                            f"⚠️  Attempt {attempt}/{max_attempts} failed for "
                            f"'{func.__name__}': {exc}. "
                            f"Retrying in {delay:.1f}s…"
                        )
                        time.sleep(delay)
                        delay *= backoff_factor
                    else:
                        logger.error(
                            f"❌ All {max_attempts} attempts failed for '{func.__name__}': {exc}"
                        )

            raise last_exception  # Re-raise the last captured exception

        return wrapper
    return decorator


# ---------------------------------------------------------------------------
# Input Validators
# ---------------------------------------------------------------------------

VALID_SIDES = {"BUY", "SELL"}

# Reasonable quantity bounds (adjustable per symbol)
MIN_QUANTITY = 0.001
MAX_QUANTITY = 1_000_000.0


def validate_symbol(symbol: str) -> str:
    """
    Normalise and basic-validate a futures trading symbol.

    Args:
        symbol: e.g. 'btcusdt', 'ETHUSDT'

    Returns:
        Upper-cased symbol string

    Raises:
        ValueError: if symbol is empty or contains invalid characters
    """
    symbol = symbol.strip().upper()

    if not symbol:
        raise ValueError("Symbol cannot be empty.")

    if not symbol.isalnum():
        raise ValueError(
            f"Invalid symbol '{symbol}'. Only alphanumeric characters are allowed."
        )

    if len(symbol) < 5 or len(symbol) > 12:
        raise ValueError(
            f"Symbol '{symbol}' length looks unusual. "
            "Expected something like 'BTCUSDT' (5–12 chars)."
        )

    return symbol


def validate_side(side: str) -> str:
    """
    Validate order side.

    Args:
        side: 'buy' or 'sell' (case-insensitive)

    Returns:
        Upper-cased side string ('BUY' or 'SELL')

    Raises:
        ValueError: if side is not BUY or SELL
    """
    side = side.strip().upper()

    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid order side '{side}'. Must be one of: {', '.join(VALID_SIDES)}"
        )

    return side


def validate_quantity(quantity: Any) -> float:
    """
    Validate that quantity is a positive finite number within allowed bounds.

    Args:
        quantity: Raw user input (string or numeric)

    Returns:
        Validated float quantity

    Raises:
        ValueError: on invalid type, non-positive value, or out-of-range
    """
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")

    if qty <= 0:
        raise ValueError(f"Quantity must be positive. Got: {qty}")

    if qty < MIN_QUANTITY:
        raise ValueError(
            f"Quantity {qty} is below the minimum allowed ({MIN_QUANTITY})."
        )

    if qty > MAX_QUANTITY:
        raise ValueError(
            f"Quantity {qty} exceeds the maximum allowed ({MAX_QUANTITY:,.0f})."
        )

    return qty


# ---------------------------------------------------------------------------
# Display / Formatting Helpers
# ---------------------------------------------------------------------------

def print_banner() -> None:
    """Print the ASCII art banner on startup."""
    banner = f"""
{Colors.CYAN}{Colors.BOLD}
╔══════════════════════════════════════════════════════════╗
║        🤖  BINANCE FUTURES TESTNET TRADING BOT  🤖       ║
║                  USDT-M Perpetual Markets                ║
╚══════════════════════════════════════════════════════════╝
{Colors.RESET}"""
    print(banner)


def print_section(title: str) -> None:
    """Print a styled section divider."""
    width = 58
    print(f"\n{Colors.BLUE}{'─' * width}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.WHITE}  {title}{Colors.RESET}")
    print(f"{Colors.BLUE}{'─' * width}{Colors.RESET}")


def print_success(msg: str) -> None:
    """Print a success message in green."""
    print(f"{Colors.GREEN}  ✅  {msg}{Colors.RESET}")


def print_error(msg: str) -> None:
    """Print an error message in red."""
    print(f"{Colors.RED}  ❌  {msg}{Colors.RESET}")


def print_info(msg: str) -> None:
    """Print an info message in cyan."""
    print(f"{Colors.CYAN}  ℹ️   {msg}{Colors.RESET}")


def print_warning(msg: str) -> None:
    """Print a warning message in yellow."""
    print(f"{Colors.YELLOW}  ⚠️   {msg}{Colors.RESET}")


def format_order_result(order: dict) -> str:
    """
    Format an order response dict into a human-readable summary string.

    Args:
        order: Binance order response dictionary

    Returns:
        Formatted multi-line string
    """
    lines = [
        f"\n{Colors.BOLD}{Colors.GREEN}  ╔══════════ ORDER CONFIRMED ══════════╗{Colors.RESET}",
        f"  {'Order ID':<18}: {order.get('orderId', 'N/A')}",
        f"  {'Symbol':<18}: {order.get('symbol', 'N/A')}",
        f"  {'Side':<18}: {order.get('side', 'N/A')}",
        f"  {'Type':<18}: {order.get('type', 'N/A')}",
        f"  {'Status':<18}: {order.get('status', 'N/A')}",
        f"  {'Qty Ordered':<18}: {order.get('origQty', 'N/A')}",
        f"  {'Qty Filled':<18}: {order.get('executedQty', 'N/A')}",
        f"  {'Avg Price':<18}: {order.get('avgPrice', 'N/A')} USDT",
        f"  {'Time in Force':<18}: {order.get('timeInForce', 'N/A')}",
        f"{Colors.BOLD}{Colors.GREEN}  ╚═════════════════════════════════════╝{Colors.RESET}",
    ]
    return "\n".join(lines)
