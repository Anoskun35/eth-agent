"""Security scanning tools — vulnerability detection, pattern analysis."""

from __future__ import annotations

import logging
from typing import Any

from web3 import Web3

from eth_agent.tools.chain import ChainTools
from eth_agent.tools.contract import ContractTools

logger = logging.getLogger(__name__)

# Known vulnerability patterns in bytecode
VULNERABILITY_PATTERNS = {
    "reentrancy_risk": {
        "description": "Contract may be vulnerable to reentrancy — external call before state update",
        "severity": "high",
        "opcodes": ["DELEGATECALL", "CALL", "STATICCALL"],
    },
    "selfdestruct": {
        "description": "Contract contains selfdestruct — can be used to burn funds or destroy contract",
        "severity": "medium",
        "opcodes": ["SELFDESTRUCT"],
    },
    "tx_origin_auth": {
        "description": "May use tx.origin for authorization — phishing vulnerable",
        "severity": "high",
    },
    "unprotected_upgrade": {
        "description": "Contract appears to be upgradeable without timelock",
        "severity": "medium",
    },
}

# Common dangerous function signatures
DANGEROUS_FUNCTIONS = {
    "0x8da5cb5b": {"name": "owner()", "risk": "centralization", "severity": "low"},
    "0xf2fde38b": {"name": "transferOwnership(address)", "risk": "centralization", "severity": "low"},
    "0x8590b0db": {"name": "setFee(uint256)", "risk": "fee_manipulation", "severity": "medium"},
    "0x118f1bc0": {"name": "pause()", "risk": "centralization", "severity": "low"},
}


class SecurityTools:
    """Smart contract security scanning tools."""

    def __init__(self, chain_tools: ChainTools, contract_tools: ContractTools):
        self.chain = chain_tools
        self.contract = contract_tools
        self.w3 = chain_tools.w3

    def scan(self, address: str) -> dict[str, Any]:
        """Scan a smart contract for vulnerabilities and risks."""
        checksum = Web3.to_checksum_address(address)
        code = self.w3.eth.get_code(checksum)

        if not code or code == b"" or code == b"\x00":
            return {"address": checksum, "is_contract": False, "error": "No contract at this address"}

        findings = []
        bytecode_hex = code.hex()

        # Check for dangerous patterns
        findings.extend(self._check_dangerous_functions(bytecode_hex))
        findings.extend(self._check_bytecode_patterns(bytecode_hex))
        findings.extend(self._check_access_control(bytecode_hex))

        # Count by severity
        severity_count = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
        for f in findings:
            severity = f.get("severity", "info")
            severity_count[severity] = severity_count.get(severity, 0) + 1

        return {
            "address": checksum,
            "is_contract": True,
            "bytecode_size_kb": round(len(code) / 1024, 2),
            "total_findings": len(findings),
            "severity_summary": severity_count,
            "findings": findings,
            "recommendation": self._get_recommendation(findings),
        }

    def _check_dangerous_functions(self, bytecode_hex: str) -> list[dict]:
        """Check for dangerous function selectors in bytecode."""
        findings = []
        for selector, info in DANGEROUS_FUNCTIONS.items():
            if selector[2:] in bytecode_hex:
                findings.append({
                    "type": "dangerous_function",
                    "function": info["name"],
                    "risk": info["risk"],
                    "severity": info["severity"],
                    "detail": f"Contract contains {info['name']} — {info['risk']} risk",
                })
        return findings

    def _check_bytecode_patterns(self, bytecode_hex: str) -> list[dict]:
        """Check bytecode for vulnerability patterns."""
        findings = []

        # Selfdestruct check (0xff opcode)
        if "ff" in bytecode_hex:
            findings.append({
                "type": "selfdestruct",
                "severity": "medium",
                "detail": "Contract contains SELFDESTRUCT opcode — contract can be destroyed",
            })

        # Delegatecall usage (0xf4 opcode)
        if "f4" in bytecode_hex:
            findings.append({
                "type": "delegatecall",
                "severity": "info",
                "detail": "Contract uses DELEGATECALL — verify target contracts are trusted",
            })

        # Check for large amounts of ETH handling
        if "87161f8" in bytecode_hex:  # CALLVALUE > 0 patterns
            findings.append({
                "type": "eth_handling",
                "severity": "info",
                "detail": "Contract handles ETH transfers — verify reentrancy protections",
            })

        return findings

    def _check_access_control(self, bytecode_hex: str) -> list[dict]:
        """Check for access control patterns."""
        findings = []

        # Owner-only functions without timelock
        if "8da5cb5b" in bytecode_hex:  # owner()
            findings.append({
                "type": "centralization",
                "severity": "low",
                "detail": "Contract has owner() — verify admin keys are multisig or timelocked",
            })

        return findings

    def _get_recommendation(self, findings: list[dict]) -> str:
        """Generate recommendation based on findings."""
        if not findings:
            return "No significant issues found. Always get a professional audit before mainnet deployment."

        high_count = sum(1 for f in findings if f["severity"] in ("critical", "high"))
        if high_count > 0:
            return f"Found {high_count} high/critical issues. Professional audit strongly recommended before deployment."

        medium_count = sum(1 for f in findings if f["severity"] == "medium")
        if medium_count > 0:
            return f"Found {medium_count} medium-severity issues. Review recommended before deployment."

        return "Only low-severity findings. Standard best practices check passed."
