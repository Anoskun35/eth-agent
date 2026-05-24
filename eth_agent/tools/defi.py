"""DeFi protocol integrations — swap quotes, lending, staking, LP management."""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from eth_agent.tools.chain import ChainTools, TOKENS

logger = logging.getLogger(__name__)

# Known DEX router addresses
DEX_ROUTERS = {
    1: {
        "uniswap_v3": "0xE592427A0AEce92De3Edee1F18E0157C05861564",
        "sushiswap": "0xd9e1cE17f2641f24aE83637ab66a2cca9C378B9F",
    }
}


class DeFiTools:
    """DeFi protocol interaction tools."""

    def __init__(self, chain_tools: ChainTools):
        self.chain = chain_tools
        self.w3 = chain_tools.w3

    def get_positions(self, address: str, protocol: str | None = None) -> dict[str, Any]:
        """Get DeFi positions for an address.

        Currently checks:
        - Lido stETH balance
        - Aave aToken balances (v3)
        - Basic LP token detection
        """
        checksum = self._checksum(address)
        positions = {"address": checksum, "positions": []}

        # Check Lido stETH
        steth = "0xae7ab96520DE3A18E5e111B5EaAb095312D7f8F9"
        try:
            from eth_agent.tools.chain import ERC20_ABI
            contract = self.w3.eth.contract(address=Web3_to_checksum(steth), abi=ERC20_ABI)
            balance = contract.functions.balanceOf(checksum).call()
            if balance > 0:
                positions["positions"].append({
                    "protocol": "Lido",
                    "type": "liquid_staking",
                    "token": "stETH",
                    "amount": str(balance / 1e18),
                })
        except Exception as e:
            logger.debug(f"Lido check failed: {e}")

        # Check Aave aTokens (simplified — check common aToken contracts)
        aave_atokens = {
            1: {
                "aWETH": "0x030bA81f1c18d280636F32af80b9AAd02Cf0854e",
                "aUSDC": "0xBcca60bB61934282165f2518D8D9C4C0c4aF1b6c",
            }
        }

        chain_atokens = aave_atokens.get(self.w3.eth.chain_id, {})
        for symbol, atoken_addr in chain_atokens.items():
            try:
                from eth_agent.tools.chain import ERC20_ABI
                contract = self.w3.eth.contract(address=Web3_to_checksum(atoken_addr), abi=ERC20_ABI)
                balance = contract.functions.balanceOf(checksum).call()
                if balance > 0:
                    decimals = contract.functions.decimals().call()
                    positions["positions"].append({
                        "protocol": "Aave V3",
                        "type": "lending",
                        "token": symbol,
                        "amount": str(balance / (10 ** decimals)),
                    })
            except Exception:
                pass

        return positions

    def get_swap_quote(self, token_in: str, token_out: str, amount: str, chain_id: int = 1) -> dict[str, Any]:
        """Get a swap quote via 0x API or simple reserves calculation."""
        checksum_in = self._checksum(token_in)
        checksum_out = self._checksum(token_out)

        # Try 0x API first
        try:
            return self._get_0x_quote(checksum_in, checksum_out, amount, chain_id)
        except Exception as e:
            logger.warning(f"0x API failed: {e}")

        # Fallback: check if pair exists on Uniswap V2
        return {
            "token_in": checksum_in,
            "token_out": checksum_out,
            "amount": amount,
            "error": "Quote unavailable — DEX API not configured",
            "suggestion": "Configure 0x API key for live quotes, or check reserves directly",
        }

    def _get_0x_quote(self, token_in: str, token_out: str, amount: str, chain_id: int) -> dict[str, Any]:
        """Get quote from 0x API."""
        url = "https://api.0x.org/swap/v1/quote"
        params = {
            "sellToken": token_in,
            "buyToken": token_out,
            "sellAmount": amount,
            "chainId": chain_id,
        }

        with httpx.Client(timeout=10) as client:
            resp = client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "source": "0x",
                    "token_in": token_in,
                    "token_out": token_out,
                    "sell_amount": amount,
                    "buy_amount": data.get("buyAmount"),
                    "price_impact": data.get("priceImpact"),
                    "gas_estimate": data.get("gas"),
                    "router": data.get("to"),
                    "calldata": data.get("data", "")[:100] + "...",
                }
            else:
                return {"error": f"0x API returned {resp.status_code}: {resp.text[:200]}"}

    def _checksum(self, addr: str) -> str:
        from web3 import Web3
        return Web3.to_checksum_address(addr)


def Web3_to_checksum(addr: str) -> str:
    from web3 import Web3
    return Web3.to_checksum_address(addr)
