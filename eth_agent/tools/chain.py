"""On-chain query tools — balances, transactions, blocks, gas, simulation."""

from __future__ import annotations

import logging
from typing import Any

from web3 import Web3

logger = logging.getLogger(__name__)

# Well-known token addresses
TOKENS = {
    1: {
        "USDC": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "USDT": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
        "WETH": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "DAI": "0x6B175474E89094C44Da98b954EedeAC495271d0F",
    }
}

ERC20_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "symbol",
        "outputs": [{"name": "", "type": "string"}],
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "name",
        "outputs": [{"name": "", "type": "string"}],
        "type": "function",
    },
]


class ChainTools:
    """On-chain query tools."""

    def __init__(self, rpc_url: str = "https://eth.llamarpc.com"):
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        self.rpc_url = rpc_url

    def get_eth_balance(self, address: str) -> dict[str, Any]:
        """Get ETH balance for an address."""
        checksum = Web3.to_checksum_address(address)
        balance_wei = self.w3.eth.get_balance(checksum)
        balance_eth = Web3.from_wei(balance_wei, "ether")
        return {
            "address": checksum,
            "balance_wei": str(balance_wei),
            "balance_eth": str(balance_eth),
            "chain_id": self.w3.eth.chain_id,
        }

    def get_token_balance(self, address: str, token: str, chain_id: int = 1) -> dict[str, Any]:
        """Get ERC-20 token balance."""
        checksum_addr = Web3.to_checksum_address(address)
        checksum_token = Web3.to_checksum_address(token)

        contract = self.w3.eth.contract(address=checksum_token, abi=ERC20_ABI)

        balance = contract.functions.balanceOf(checksum_addr).call()
        decimals = contract.functions.decimals().call()
        symbol = contract.functions.symbol().call()

        return {
            "address": checksum_addr,
            "token": checksum_token,
            "symbol": symbol,
            "balance_raw": str(balance),
            "balance": str(balance / (10 ** decimals)),
            "decimals": decimals,
            "chain_id": chain_id,
        }

    def get_transactions(self, address: str, limit: int = 10) -> dict[str, Any]:
        """Get recent transactions for an address.

        Note: Requires archive node or Etherscan-compatible API.
        This is a simplified version using the latest block.
        """
        checksum = Web3.to_checksum_address(address)
        latest = self.w3.eth.get_block("latest")

        # Get recent blocks and filter for transactions involving this address
        recent_txs = []
        for block_num in range(latest["number"], max(latest["number"] - 100, 0), -1):
            block = self.w3.eth.get_block(block_num, full_transactions=True)
            for tx in block["transactions"]:
                if (
                    tx.get("from") and tx["from"].lower() == checksum.lower()
                ) or (
                    tx.get("to") and tx["to"] and tx["to"].lower() == checksum.lower()
                ):
                    recent_txs.append({
                        "hash": tx["hash"].hex(),
                        "from": tx["from"],
                        "to": tx.get("to", "contract creation"),
                        "value": str(Web3.from_wei(tx["value"], "ether")),
                        "block": block_num,
                        "gas_price": str(Web3.from_wei(tx["gasPrice"], "gwei")) if "gasPrice" in tx else None,
                    })
                    if len(recent_txs) >= limit:
                        break
            if len(recent_txs) >= limit:
                break

        return {
            "address": checksum,
            "transactions": recent_txs,
            "count": len(recent_txs),
            "scan_range": f"{latest['number']} - {max(latest['number'] - 100, 0)}",
        }

    def get_block(self, block_number: int | str = "latest") -> dict[str, Any]:
        """Get block information."""
        block = self.w3.eth.get_block(block_number)
        return {
            "number": block["number"],
            "hash": block["hash"].hex(),
            "timestamp": block["timestamp"],
            "transactions": len(block["transactions"]),
            "gas_used": block["gasUsed"],
            "gas_limit": block["gasLimit"],
            "base_fee": str(Web3.from_wei(block.get("baseFeePerGas", 0), "gwei")) if "baseFeePerGas" in block else None,
        }

    def get_gas_price(self) -> dict[str, Any]:
        """Get current gas price estimates."""
        latest_block = self.w3.eth.get_block("latest")
        base_fee = latest_block.get("baseFeePerGas", 0)

        return {
            "base_fee_gwei": str(Web3.from_wei(base_fee, "gwei")),
            "chain_id": self.w3.eth.chain_id,
            "suggested": {
                "slow": str(Web3.from_wei(int(base_fee * 1.1), "gwei")),
                "standard": str(Web3.from_wei(int(base_fee * 1.2), "gwei")),
                "fast": str(Web3.from_wei(int(base_fee * 1.5), "gwei")),
            },
        }

    def simulate(self, to: str, data: str = "0x", value: str = "0", from_address: str | None = None) -> dict[str, Any]:
        """Simulate a transaction."""
        tx_params = {
            "to": Web3.to_checksum_address(to),
            "data": bytes.fromhex(data[2:]) if data.startswith("0x") else bytes.fromhex(data),
            "value": int(value),
        }
        if from_address:
            tx_params["from"] = Web3.to_checksum_address(from_address)

        try:
            result = self.w3.eth.call(tx_params)
            return {
                "success": True,
                "result_hex": "0x" + result.hex(),
                "result_length": len(result),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }
