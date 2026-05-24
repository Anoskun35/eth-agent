"""Portfolio aggregation and analysis tools."""

from __future__ import annotations

import logging
from typing import Any

from web3 import Web3

from eth_agent.tools.chain import ChainTools, TOKENS, ERC20_ABI

logger = logging.getLogger(__name__)


class PortfolioTools:
    """Portfolio management tools — balances, positions, analysis."""

    def __init__(self, chain_tools: ChainTools):
        self.chain = chain_tools
        self.w3 = chain_tools.w3

    def get_balance(self, address: str, token: str | None = None, chain_id: int = 1) -> dict[str, Any]:
        """Get ETH or ERC-20 token balance."""
        checksum = Web3.to_checksum_address(address)

        if token:
            return self.chain.get_token_balance(checksum, token, chain_id)
        else:
            return self.chain.get_eth_balance(checksum)

    def get_balances(self, address: str, chain_id: int = 1) -> dict[str, Any]:
        """Get all major token balances for an address."""
        checksum = Web3.to_checksum_address(address)
        chain_tokens = TOKENS.get(chain_id, TOKENS.get(1, {}))

        balances = {
            "address": checksum,
            "chain_id": chain_id,
            "eth": {},
            "tokens": [],
        }

        # ETH balance
        eth_info = self.chain.get_eth_balance(checksum)
        balances["eth"] = {
            "symbol": "ETH",
            "balance": eth_info["balance_eth"],
            "balance_wei": eth_info["balance_wei"],
        }

        # ERC-20 token balances
        for symbol, token_addr in chain_tokens.items():
            try:
                info = self.chain.get_token_balance(checksum, token_addr, chain_id)
                if float(info["balance"]) > 0:
                    balances["tokens"].append({
                        "symbol": info["symbol"],
                        "balance": info["balance"],
                        "address": token_addr,
                        "decimals": info["decimals"],
                    })
            except Exception as e:
                logger.debug(f"Failed to get {symbol} balance: {e}")

        # Sort tokens by balance (descending)
        balances["tokens"].sort(key=lambda t: float(t["balance"]), reverse=True)
        return balances
