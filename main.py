#!/usr/bin/env python3
# main.py
# CLI entry point for the Binance Futures Testnet Trading Bot.
# Loads environment variables, initialises the client, and runs the menu loop.

import sys
import os

# Load .env BEFORE any app imports that read os.getenv()
from dotenv import load_dotenv
load_dotenv()

from app.logger import logger, setup_logger
from app.client import BinanceClient
from app.trading import TradingManager
from app.utils import (
    print_banner,
    print_section,
    print_success,
    print_error,
    print_info,
    print_warning,
    Colors,
)


# ---------------------------------------------------------------------------
# Menu definition
# ---------------------------------------------------------------------------

MENU_ITEMS = {
    "1": "Place Market BUY Order",
    "2": "Place Market SELL Order",
    "3": "Fetch Account Balance",
    "4": "Fetch Symbol Price",
    "5": "View Open Positions",
    "6": "View Order History",
    "0": "Exit",
}


def print_menu() -> None:
    """Render the interactive CLI menu."""
    print_section("🗂️   Main Menu")
    for key, label in MENU_ITEMS.items():
        icon = "🚀" if key == "1" else (
               "📉" if key == "2" else (
               "💼" if key == "3" else (
               "💰" if key == "4" else (
               "📈" if key == "5" else (
               "📜" if key == "6" else "🚪")))))
        color = Colors.RED if key == "0" else Colors.WHITE
        print(f"  {color}[{key}] {icon}  {label}{Colors.RESET}")
    print()


def get_input(prompt: str, default: str = "") -> str:
    """
    Prompt the user for input, supporting a default value.

    Args:
        prompt  : Text displayed before the cursor
        default : Value used if the user presses Enter without typing

    Returns:
        Stripped string entered by the user (or default)
    """
    suffix = f" [{default}]" if default else ""
    try:
        value = input(f"  {Colors.CYAN}➤  {prompt}{suffix}: {Colors.RESET}").strip()
        return value if value else default
    except (EOFError, KeyboardInterrupt):
        return default


# ---------------------------------------------------------------------------
# Action handlers
# ---------------------------------------------------------------------------

def handle_place_order(manager: TradingManager, side: str) -> None:
    """Collect order parameters from the user and submit."""
    side_label = "BUY 🟢" if side == "BUY" else "SELL 🔴"
    print_section(f"📝  Place Market {side_label} Order")

    symbol   = get_input("Symbol (e.g. BTCUSDT)", "BTCUSDT")
    qty_str  = get_input("Quantity (e.g. 0.01)")

    if not qty_str:
        print_error("Quantity is required.")
        return

    try:
        quantity = float(qty_str)
    except ValueError:
        print_error(f"'{qty_str}' is not a valid number.")
        return

    reduce_only_str = get_input("Reduce-only position? (y/N)", "N").upper()
    reduce_only     = reduce_only_str == "Y"

    # Confirm before submitting
    print(
        f"\n  {Colors.YELLOW}Confirm: {side} {quantity} {symbol.upper()}"
        f"  (reduceOnly={reduce_only}){Colors.RESET}"
    )
    confirm = get_input("Proceed? (y/N)", "N").upper()
    if confirm != "Y":
        print_warning("Order cancelled by user.")
        return

    manager.place_order(symbol, side, quantity, reduce_only)


def handle_balance(manager: TradingManager) -> None:
    manager.show_balance()


def handle_price(manager: TradingManager) -> None:
    symbol = get_input("Symbol (e.g. BTCUSDT)", "BTCUSDT")
    manager.show_price(symbol)


def handle_positions(manager: TradingManager) -> None:
    symbol = get_input("Symbol filter (leave blank for all)", "")
    manager.show_positions(symbol if symbol else None)


def handle_history(manager: TradingManager) -> None:
    symbol    = get_input("Symbol (e.g. BTCUSDT)", "BTCUSDT")
    limit_str = get_input("Number of records", "5")
    try:
        limit = int(limit_str)
    except ValueError:
        limit = 5
    manager.show_order_history(symbol, limit)


# ---------------------------------------------------------------------------
# Initialisation
# ---------------------------------------------------------------------------

def initialise() -> TradingManager:
    """
    Load config, create the Binance client, and return a TradingManager.

    Exits with a helpful message if credentials are missing or unreachable.
    """
    print_info("Loading environment variables…")

    try:
        client  = BinanceClient()
        manager = TradingManager(client)
        print_success("Connected to Binance Futures Testnet!")
        return manager

    except EnvironmentError as exc:
        print_error(str(exc))
        print_info("Copy .env.example to .env and add your testnet API keys.")
        sys.exit(1)

    except RuntimeError as exc:
        print_error(str(exc))
        print_info("Check your internet connection and try again.")
        sys.exit(1)

    except Exception as exc:
        print_error(f"Unexpected startup error: {exc}")
        logger.exception("Startup failure")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main() -> None:
    """Entry point: render banner, init, then run the interactive menu loop."""
    print_banner()
    manager = initialise()

    # Show the server time as a quick sanity-check
    try:
        srv = manager.client.get_server_time()
        from datetime import datetime, timezone
        ts = datetime.fromtimestamp(srv["serverTime"] / 1000, tz=timezone.utc)
        print_info(f"Server time: {ts.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    except Exception:
        pass  # non-critical

    while True:
        print_menu()

        choice = get_input("Select an option").strip()

        if choice == "1":
            handle_place_order(manager, "BUY")

        elif choice == "2":
            handle_place_order(manager, "SELL")

        elif choice == "3":
            handle_balance(manager)

        elif choice == "4":
            handle_price(manager)

        elif choice == "5":
            handle_positions(manager)

        elif choice == "6":
            handle_history(manager)

        elif choice == "0":
            print(f"\n{Colors.CYAN}  👋  Goodbye! Happy trading.{Colors.RESET}\n")
            logger.info("User exited the application.")
            sys.exit(0)

        else:
            print_warning(f"Unknown option '{choice}'. Please choose from the menu.")

        # Pause so the user can read the output before re-rendering the menu
        input(f"\n  {Colors.BLUE}Press Enter to return to the menu…{Colors.RESET}")


if __name__ == "__main__":
    main()
