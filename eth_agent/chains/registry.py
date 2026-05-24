"""EVM chain registry — RPC endpoints, chain IDs, explorer URLs."""

from __future__ import annotations
from dataclasses import dataclass

CHAINS = {
    1: {"name": "Ethereum", "rpc": "https://eth.llamarpc.com", "explorer": "https://etherscan.io"},
    137: {"name": "Polygon", "rpc": "https://polygon-rpc.com", "explorer": "https://polygonscan.com"},
    42161: {"name": "Arbitrum", "rpc": "https://arb1.arbitrum.io/rpc", "explorer": "https://arbiscan.io"},
    10: {"name": "Optimism", "rpc": "https://mainnet.optimism.io", "explorer": "https://optimistic.etherscan.io"},
    8453: {"name": "Base", "rpc": "https://mainnet.base.org", "explorer": "https://basescan.org"},
    56: {"name": "BSC", "rpc": "https://bsc-dataseed.binance.org", "explorer": "https://bscscan.com"},
    43114: {"name": "Avalanche", "rpc": "https://api.avax.network/ext/bc/C/rpc", "explorer": "https://snowtrace.io"},
}


@dataclass
class ChainInfo:
    chain_id: int
    name: str
    rpc_url: str
    explorer_url: str


def get_chain(chain_id: int) -> ChainInfo | None:
    info = CHAINS.get(chain_id)
    if not info:
        return None
    return ChainInfo(chain_id=chain_id, name=info["name"], rpc_url=info["rpc"], explorer_url=info["explorer"])


def list_chains() -> list[ChainInfo]:
    return [ChainInfo(chain_id=cid, name=info["name"], rpc_url=info["rpc"], explorer_url=info["explorer"]) for cid, info in CHAINS.items()]
