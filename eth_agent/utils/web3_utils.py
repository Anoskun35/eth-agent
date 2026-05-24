"""Web3 utility helpers — gas estimation, nonce management, address validation."""

from __future__ import annotations
from web3 import Web3


def is_valid_address(address: str) -> bool:
    """Check if an address is a valid Ethereum address."""
    try:
        Web3.to_checksum_address(address)
        return True
    except Exception:
        return False


def to_checksum(address: str) -> str:
    """Convert an address to checksum format."""
    return Web3.to_checksum_address(address)


def shorten_address(address: str, chars: int = 6) -> str:
    """Shorten an address for display: 0x1234...abcd."""
    return f"{address[:chars+2]}...{address[-chars:]}"


def wei_to_eth(wei: int | str) -> str:
    """Convert wei to ether."""
    return str(Web3.from_wei(int(wei), "ether"))


def eth_to_wei(eth: float | str) -> int:
    """Convert ether to wei."""
    return int(Web3.to_wei(float(eth), "ether"))


def gwei_to_wei(gwei: float | str) -> int:
    """Convert gwei to wei."""
    return int(Web3.to_wei(float(gwei), "gwei"))


def format_gas(gas_gwei: float) -> dict[str, str]:
    """Format gas price into human-readable estimates."""
    return {
        "slow": f"{gas_gwei * 1.0:.1f} gwei",
        "standard": f"{gas_gwei * 1.2:.1f} gwei",
        "fast": f"{gas_gwei * 1.5:.1f} gwei",
    }
