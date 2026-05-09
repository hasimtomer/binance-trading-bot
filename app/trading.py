# app/trading.py
# TradingManager: high-level trading operations built on top of BinanceClient.
# Each method validates inputs, delegates to the client, and formats output.

from typing import Optional

from app.client import BinanceClient
from app.logger import logger
from app.utils import (
    validate_symbol,
    validate_side,
    validate_quantity,
    format_order_result,
    print_section,
    print_success,
    print_error,
    print_info,
    print_warning,
    Colors,
)


class TradingManager:
    """
    Provides high-level trading actions:
    - Place buy / sell market orders
    - Display account balance
    - Display symbol price
    - Display open positions
    - Display recent order history

    All methods catch exceptions, log them, and return None on failure
    so the CLI can continue running after an error.
    """

    def __init__(self, client: BinanceClient) -> None:
        """
        Args:
            client: An initialised BinanceClient instance
        """
        self.client = client
        logger.info("TradingManager ready.")

    # ------------------------------------------------------------------
    # Market Order
    # ------------------------------------------------------------------

    def place_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        reduce_only: bool = False,
    ) -> Optional[dict]:
        """
        Validate inputs and place a market order.

        Args:
            symbol      : e.g. 'BTCUSDT'
            side        : 'BUY' or 'SELL'
            quantity    : Positive float (contract qty)
            reduce_only : True to close a position

        Returns:
            Order response dict on success, None on failure
        """
        # --- Validate ---
        try:
            symbol   = validate_symbol(symbol)
            side     = validate_side(side)
            quantity = validate_quantity(quantity)
        except ValueError as exc:
            print_error(f"Validation error: {exc}")
            logger.warning("Order rejected by validation: %s", exc)
            return None

        # --- Execute ---
        try:
            order = self.client.place_market_order(
                symbol=symbol,
                side=side,
                quantity=quantity,
                reduce_only=reduce_only,
            )
            print(format_order_result(order))
            return order

        except Exception as exc:
            print_error(f"Order failed: {exc}")
            logger.error("place_order error: %s", exc)
            return None

    # ------------------------------------------------------------------
    # Account Balance
    # ------------------------------------------------------------------

    def show_balance(self) -> None:
        """Fetch and pretty-print the futures account balance."""
        print_section("📊  Account Balance")

        try:
            balances = self.client.get_account_balance()

            # Only display assets with a non-zero balance
            non_zero = [
                b for b in balances
                if float(b.get("balance", 0)) != 0
            ]

            if not non_zero:
                print_warning("No balances found. Your testnet account may be empty.")
                print_info("Visit https://testnet.binancefuture.com to fund your account.")
                return

            # Header row
            header = f"  {'Asset':<10} {'Balance':>18} {'Available':>18} {'Unrealised PnL':>18}"
            print(f"\n{Colors.BOLD}{Colors.WHITE}{header}{Colors.RESET}")
            print(f"  {'─'*10} {'─'*18} {'─'*18} {'─'*18}")

            for b in non_zero:
                asset    = b.get("asset", "N/A")
                balance  = float(b.get("balance", 0))
                avail    = float(b.get("availableBalance", 0))
                pnl      = float(b.get("unrealizedProfit", 0))

                pnl_color = Colors.GREEN if pnl >= 0 else Colors.RED
                pnl_str   = f"{pnl_color}{pnl:>+18.4f}{Colors.RESET}"

                print(
                    f"  {asset:<10} {balance:>18.4f} {avail:>18.4f} {pnl_str}"
                )

            print()

        except Exception as exc:
            print_error(f"Could not fetch balance: {exc}")
            logger.error("show_balance error: %s", exc)

    # ------------------------------------------------------------------
    # Symbol Price
    # ------------------------------------------------------------------

    def show_price(self, symbol: str) -> None:
        """
        Fetch and display the current mark price for a symbol.

        Args:
            symbol: e.g. 'BTCUSDT'
        """
        try:
            symbol = validate_symbol(symbol)
        except ValueError as exc:
            print_error(str(exc))
            return

        print_section(f"💰  Price: {symbol}")

        try:
            data = self.client.get_symbol_price(symbol)

            mark_price  = float(data.get("markPrice", 0))
            index_price = float(data.get("indexPrice", 0))
            funding_rate = float(data.get("lastFundingRate", 0)) * 100  # percent

            print(f"\n  {Colors.BOLD}Symbol       :{Colors.RESET}  {symbol}")
            print(f"  {Colors.BOLD}Mark Price   :{Colors.RESET}  {Colors.YELLOW}{mark_price:,.4f} USDT{Colors.RESET}")
            print(f"  {Colors.BOLD}Index Price  :{Colors.RESET}  {index_price:,.4f} USDT")

            fr_color = Colors.GREEN if funding_rate >= 0 else Colors.RED
            print(f"  {Colors.BOLD}Funding Rate :{Colors.RESET}  {fr_color}{funding_rate:+.4f}%{Colors.RESET}\n")

        except Exception as exc:
            print_error(f"Could not fetch price for '{symbol}': {exc}")
            logger.error("show_price error: %s", exc)

    # ------------------------------------------------------------------
    # Open Positions
    # ------------------------------------------------------------------

    def show_positions(self, symbol: Optional[str] = None) -> None:
        """
        Display open futures positions.

        Args:
            symbol: Optional filter. If None, shows all open positions.
        """
        label = symbol.upper() if symbol else "All Symbols"
        print_section(f"📈  Open Positions — {label}")

        if symbol:
            try:
                symbol = validate_symbol(symbol)
            except ValueError as exc:
                print_error(str(exc))
                return

        try:
            positions = self.client.get_open_positions(symbol)

            if not positions:
                print_info("No open positions found.")
                return

            header = (
                f"  {'Symbol':<12} {'Side':<6} {'Amount':>12} "
                f"{'Entry Price':>14} {'Mark Price':>14} {'Unrealised PnL':>18}"
            )
            print(f"\n{Colors.BOLD}{Colors.WHITE}{header}{Colors.RESET}")
            print(f"  {'─'*12} {'─'*6} {'─'*12} {'─'*14} {'─'*14} {'─'*18}")

            for p in positions:
                amt   = float(p.get("positionAmt", 0))
                entry = float(p.get("entryPrice", 0))
                mark  = float(p.get("markPrice", 0))
                pnl   = float(p.get("unrealizedProfit", 0))
                side  = "LONG" if amt > 0 else "SHORT"

                pnl_color  = Colors.GREEN if pnl >= 0 else Colors.RED
                side_color = Colors.GREEN if side == "LONG" else Colors.RED

                print(
                    f"  {p.get('symbol', ''):<12} "
                    f"{side_color}{side:<6}{Colors.RESET} "
                    f"{abs(amt):>12.4f} "
                    f"{entry:>14,.4f} "
                    f"{mark:>14,.4f} "
                    f"{pnl_color}{pnl:>+18.4f}{Colors.RESET}"
                )

            print()

        except Exception as exc:
            print_error(f"Could not fetch positions: {exc}")
            logger.error("show_positions error: %s", exc)

    # ------------------------------------------------------------------
    # Order History
    # ------------------------------------------------------------------

    def show_order_history(self, symbol: str, limit: int = 5) -> None:
        """
        Display recent order history for a symbol.

        Args:
            symbol : Trading pair symbol
            limit  : Number of recent orders to display (default 5)
        """
        try:
            symbol = validate_symbol(symbol)
        except ValueError as exc:
            print_error(str(exc))
            return

        print_section(f"📜  Order History — {symbol} (last {limit})")

        try:
            orders = self.client.get_order_history(symbol, limit)

            if not orders:
                print_info(f"No orders found for {symbol}.")
                return

            header = (
                f"  {'OrderId':<14} {'Side':<6} {'Type':<10} "
                f"{'Qty':>10} {'Avg Price':>12} {'Status':<12}"
            )
            print(f"\n{Colors.BOLD}{Colors.WHITE}{header}{Colors.RESET}")
            print(f"  {'─'*14} {'─'*6} {'─'*10} {'─'*10} {'─'*12} {'─'*12}")

            for o in orders:
                side  = o.get("side", "")
                color = Colors.GREEN if side == "BUY" else Colors.RED

                print(
                    f"  {str(o.get('orderId', '')):<14} "
                    f"{color}{side:<6}{Colors.RESET} "
                    f"{o.get('type', ''):<10} "
                    f"{float(o.get('executedQty', 0)):>10.4f} "
                    f"{float(o.get('avgPrice', 0)):>12,.4f} "
                    f"{o.get('status', ''):<12}"
                )

            print()

        except Exception as exc:
            print_error(f"Could not fetch order history: {exc}")
            logger.error("show_order_history error: %s", exc)
