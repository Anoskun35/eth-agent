"""Smart contract analysis tools — ABI parsing, function decoding, pattern detection."""

from __future__ import annotations

import json
import logging
from typing import Any

from web3 import Web3

from eth_agent.tools.chain import ChainTools, ERC20_ABI

logger = logging.getLogger(__name__)

# Common contract patterns (function selectors)
KNOWN_SELECTORS = {
    "0xa9059cbb": "transfer(address,uint256)",
    "0x23b872dd": "transferFrom(address,address,uint256)",
    "0x095ea7b3": "approve(address,uint256)",
    "0xdd62ed3e": "allowance(address,address)",
    "0x18160ddd": "totalSupply()",
    "0x70a08231": "balanceOf(address)",
    "0x1249c58b": "minted()",
    "0x40c10f19": "mint(address,uint256)",
    "0x8da5cb5b": "owner()",
    "0x7150185e": "renounceOwnership()",
    "0x39509351": "increaseAllowance(address,uint256)",
    "0xa457c2d7": "decreaseAllowance(address,uint256)",
}


class ContractTools:
    """Smart contract analysis tools."""

    def __init__(self, chain_tools: ChainTools):
        self.chain = chain_tools
        self.w3 = chain_tools.w3

    def analyze(self, address: str, chain_id: int = 1) -> dict[str, Any]:
        """Analyze a smart contract — identify functions, patterns, and characteristics."""
        checksum = Web3.to_checksum_address(address)

        # Check if it's a contract
        code = self.w3.eth.get_code(checksum)
        if not code or code == b"" or code == b"\x00":
            return {"address": checksum, "is_contract": False, "error": "No contract code at this address"}

        # Try to get known token info
        token_info = self._get_token_info(checksum)

        # Analyze bytecode patterns
        bytecode_analysis = self._analyze_bytecode(code)

        # Try common ABI functions
        function_results = self._probe_common_functions(checksum)

        return {
            "address": checksum,
            "is_contract": True,
            "bytecode_size": len(code),
            "token_info": token_info,
            "bytecode_analysis": bytecode_analysis,
            "probed_functions": function_results,
            "chain_id": chain_id,
        }

    def decode_function(self, data: str) -> dict[str, Any]:
        """Decode transaction calldata using known function signatures."""
        if not data or data == "0x":
            return {"error": "No calldata to decode"}

        calldata = data[2:] if data.startswith("0x") else data
        if len(calldata) < 8:
            return {"error": "Calldata too short for function selector"}

        selector = "0x" + calldata[:8]

        # Try to match known selectors
        sig = KNOWN_SELECTORS.get(selector)
        if sig:
            # Parse parameters from calldata
            param_data = calldata[8:]
            params = []
            for i in range(0, len(param_data), 64):
                chunk = param_data[i:i+64]
                if chunk:
                    params.append({
                        "offset": i // 64,
                        "hex": "0x" + chunk,
                        "int": int(chunk, 16) if chunk else 0,
                    })

            return {
                "selector": selector,
                "signature": sig,
                "parameters": params,
                "decoded": True,
            }

        return {
            "selector": selector,
            "signature": "unknown",
            "parameters": [{"hex": "0x" + calldata[8:]}],
            "decoded": False,
            "hint": "Not in known selector database — upload ABI for full decoding",
        }

    def _get_token_info(self, address: str) -> dict[str, Any] | None:
        """Try to get ERC-20 token info."""
        try:
            contract = self.w3.eth.contract(address=address, abi=ERC20_ABI)
            return {
                "name": contract.functions.name().call(),
                "symbol": contract.functions.symbol().call(),
                "decimals": contract.functions.decimals().call(),
                "total_supply": str(contract.functions.totalSupply().call()),
                "is_erc20": True,
            }
        except Exception:
            return {"is_erc20": False}

    def _analyze_bytecode(self, bytecode: bytes) -> dict[str, Any]:
        """Analyze bytecode for common patterns."""
        hex_code = bytecode.hex()
        patterns = []

        # Check for common patterns
        if "73" + "000000000000000000000000" in hex_code:
            patterns.append("has_proxy_pattern")

        if "f3" in hex_code[-4:]:  # RETURN opcode near end
            patterns.append("standard_return")

        if "6080604052" in hex_code[:20]:
            patterns.append("solidity_optimized")

        if "608060405260043610" in hex_code[:30]:
            patterns.append("solidity_with_constructor")

        # Check for CREATE/CREATE2
        if "f5" in hex_code:  # CREATE2
            patterns.append("uses_create2")

        # Check for selfdestruct
        if "ff" in hex_code:
            patterns.append("may_use_selfdestruct")

        return {
            "size_bytes": len(bytecode),
            "size_kb": round(len(bytecode) / 1024, 2),
            "patterns": patterns,
            "is_proxy": "has_proxy_pattern" in patterns,
        }

    def _probe_common_functions(self, address: str) -> dict[str, Any]:
        """Try calling common functions to see what's available."""
        results = {}

        # Try balanceOf(0x0)
        try:
            contract = self.w3.eth.contract(address=address, abi=ERC20_ABI)
            results["balanceOf"] = "available"
        except Exception:
            results["balanceOf"] = "unavailable"

        # Try owner()
        try:
            owner_sig = Web3.keccak(text="owner()")[:4]
            result = self.w3.eth.call({"to": address, "data": owner_sig})
            if result and len(result) == 32:
                owner = "0x" + result[12:].hex()
                results["owner"] = owner
            else:
                results["owner"] = "no return"
        except Exception:
            results["owner"] = "unavailable"

        return results
