# app/client.py
# BinanceClient: wraps the Binance Futures Testnet REST API.
# All network calls use the retry decorator to handle transient failures.

import os
from typing import Optional

from binance.um_futures import UMFutures   # USDT-M Futures client
from binance.error import ClientError, ServerError

from app.logger import logger
from app.utils import retry


class BinanceClient:
    """
    Manages the connection to the Binance USDT-M Futures Testnet.

    Responsibilities:
    - Load API credentials from environment variables
    - Provide a ready-to-use UMFutures client instance
    - Test connectivity on initialisation
    - Expose thin wrappers around common endpoints with retry & logging
    """

    # Binance Futures Testnet base URL
    TESTNET_BASE_URL = "https://testnet.binancefuture.com"

    def __init__(self) -> None:
        """
        Initialise the client by reading credentials from the environment
        and verifying connectivity to the testnet.

        Raises:
            EnvironmentError : if API_KEY or API_SECRET are not set
            RuntimeError     : if the connectivity ping fails
        """
        self.api_key    = os.getenv("BINANCE_API_KEY", "").strip()
        self.api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

        if not self.api_key or not self.api_secret:
            raise EnvironmentError(
                "BINANCE_API_KEY and BINANCE_API_SECRET must be set in the .env file. "
                "See README.md for instructions on generating testnet API keys."
            )

        # Instantiate the UMFutures client (USDT-M Perpetuals)
        self._client = UMFutures(
            key=self.api_key,
            secret=self.api_secret,
            base_url=self.TESTNET_BASE_URL,
        )

        logger.info("BinanceClient initialised → Testnet: %s", self.TESTNET_BASE_URL)
        self._test_connectivity()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _test_connectivity(self) -> None:
        """
        Ping the testnet server to confirm the connection is live.

        Raises:
            RuntimeError: if the ping fails
        """
        try:
            self._client.ping()
            logger.info("✅ Connected to Binance Futures Testnet successfully.")
        except (ClientError, ServerError) as exc:
            raise RuntimeError(
                f"Cannot reach Binance Futures Testnet: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Public API wrappers
    # ------------------------------------------------------------------

    @retry(max_attempts=3, delay_seconds=2.0, exceptions=(ClientError, ServerError, Exception))
    def get_server_time(self) -> dict:
        """
        Fetch the current server time from Binance.

        Returns:
            dict: {"serverTime": <unix ms>}
        """
        response = self._client.time()
        logger.debug("Server time: %s", response)
        return response

    @retry(max_attempts=3, delay_seconds=2.0, exceptions=(ClientError, ServerError, Exception))
    def get_symbol_price(self, symbol: str) -> dict:
        """
        Fetch the latest mark price for a given symbol.

        Args:
            symbol: e.g. 'BTCUSDT'

        Returns:
            dict containing 'symbol', 'markPrice', 'indexPrice', etc.
        """
        try:
            response = self._client.mark_price(symbol=symbol)
            logger.debug("Mark price for %s: %s", symbol, response)
            return response
        except ClientError as exc:
            logger.error("Failed to fetch price for %s: %s", symbol, exc)
            raise

    @retry(max_attempts=3, delay_seconds=2.0, exceptions=(ClientError, ServerError, Exception))
    def get_account_balance(self) -> list:
        """
        Fetch the futures account balance for all assets.

        Returns:
            List of balance dicts, each with 'asset', 'balance',
            'availableBalance', 'unrealizedProfit', etc.
        """
        try:
            response = self._client.balance(recvWindow=6000)
            logger.debug("Account balances retrieved: %d assets", len(response))
            return response
        except ClientError as exc:
            logger.error("Failed to fetch account balance: %s", exc)
            raise

    @retry(max_attempts=3, delay_seconds=2.0, exceptions=(ClientError, ServerError, Exception))
    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        reduce_only: bool = False,
    ) -> dict:
        """
        Place a MARKET order on USDT-M Futures Testnet.

        Args:
            symbol      : Trading pair, e.g. 'BTCUSDT'
            side        : 'BUY' or 'SELL'
            quantity    : Number of contracts / base asset units
            reduce_only : True to close a position without opening a new one

        Returns:
            Full order response dict from Binance

        Raises:
            ClientError : on API-level errors (invalid symbol, insufficient margin, etc.)
        """
        try:
            params: dict = {
                "symbol":   symbol,
                "side":     side,
                "type":     "MARKET",
                "quantity": quantity,
            }
            if reduce_only:
                params["reduceOnly"] = "true"

            logger.info(
                "Placing MARKET %s order: symbol=%s  qty=%s  reduceOnly=%s",
                side, symbol, quantity, reduce_only,
            )
            response = self._client.new_order(**params)
            logger.info(
                "Order placed ✅  orderId=%s  status=%s",
                response.get("orderId"),
                response.get("status"),
            )
            return response

        except ClientError as exc:
            logger.error(
                "Order FAILED ❌  symbol=%s  side=%s  qty=%s  error=%s",
                symbol, side, quantity, exc,
            )
            raise

    @retry(max_attempts=3, delay_seconds=2.0, exceptions=(ClientError, ServerError, Exception))
    def get_open_positions(self, symbol: Optional[str] = None) -> list:
        """
        Fetch open positions, optionally filtered by symbol.

        Args:
            symbol: If provided, filter results to this symbol only.

        Returns:
            List of position dicts with 'symbol', 'positionAmt',
            'entryPrice', 'unrealizedProfit', etc.
        """
        try:
            kwargs = {"recvWindow": 6000}
            if symbol:
                kwargs["symbol"] = symbol
            response = self._client.get_position_risk(**kwargs)
            # Filter to non-zero positions for readability
            open_pos = [p for p in response if float(p.get("positionAmt", 0)) != 0]
            logger.debug("Open positions retrieved: %d", len(open_pos))
            return open_pos
        except ClientError as exc:
            logger.error("Failed to fetch positions: %s", exc)
            raise

    @retry(max_attempts=3, delay_seconds=2.0, exceptions=(ClientError, ServerError, Exception))
    def get_order_history(self, symbol: str, limit: int = 5) -> list:
        """
        Fetch the most recent orders for a symbol.

        Args:
            symbol : Trading pair symbol
            limit  : Max number of orders to return (default 5)

        Returns:
            List of order dicts
        """
        try:
            response = self._client.get_all_orders(
                symbol=symbol, limit=limit, recvWindow=6000
            )
            logger.debug("Order history for %s: %d records", symbol, len(response))
            return response
        except ClientError as exc:
            logger.error("Failed to fetch order history for %s: %s", symbol, exc)
            raise

    # ------------------------------------------------------------------
    # Property
    # ------------------------------------------------------------------

    @property
    def raw(self) -> UMFutures:
        """
        Expose the underlying UMFutures client for advanced usage.

        Example:
            client.raw.exchange_info()
        """
        return self._client
