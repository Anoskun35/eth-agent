# eth-agent

> AI-powered Ethereum toolkit — natural language interface for portfolio queries, transaction execution, contract analysis, and DeFi monitoring.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## What it does

eth-agent is an autonomous AI agent that interacts with Ethereum and EVM-compatible chains. Ask questions in plain English, and the agent reasons through the best approach — querying on-chain data, analyzing smart contracts, monitoring DeFi positions, and executing transactions.

### Core capabilities

- **Portfolio Intelligence** — Query token balances, NFT holdings, transaction history across multiple wallets. AI interprets results and provides actionable insights.
- **Smart Contract Analysis** — Upload a contract address or ABI, and the agent analyzes functionality, detects common vulnerabilities (reentrancy, overflow, access control), and suggests improvements.
- **DeFi Monitoring** — Track LP positions, staking rewards, yield farming APYs. Agent rebalances portfolios and claims rewards autonomously.
- **Transaction Planning** — Describe what you want to do in natural language ("swap 500 USDC for ETH on Uniswap"), and the agent builds, simulates, and executes the optimal transaction.
- **Multi-chain Support** — Ethereum, Arbitrum, Optimism, Base, Polygon, BSC — unified interface across all major EVM chains.

## Architecture

```
eth-agent/
├── eth_agent/
│   ├── __init__.py
│   ├── agent.py          # Core AI agent loop — reasoning + tool execution
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── chain.py      # On-chain queries (balances, tx history, blocks)
│   │   ├── contract.py   # Contract interaction (read/write, ABI parsing)
│   │   ├── defi.py       # DeFi protocol integrations (Uniswap, Aave, Lido)
│   │   ├── portfolio.py  # Portfolio aggregation and analysis
│   │   └── security.py   # Contract vulnerability scanning
│   ├── models/
│   │   ├── __init__.py
│   │   └── provider.py   # Multi-model routing (Claude, GPT, Gemini, MiMo)
│   ├── chains/
│   │   ├── __init__.py
│   │   └── registry.py   # EVM chain registry (RPC endpoints, chain IDs)
│   └── utils/
│       ├── __init__.py
│       └── web3_utils.py  # Web3 helpers (gas estimation, nonce management)
├── pyproject.toml
├── README.md
└── LICENSE
```

## How it works

1. User sends a natural language request
2. Agent decomposes into subtasks using chain-of-thought reasoning
3. Selects appropriate tools (chain queries, contract calls, DeFi operations)
4. Executes tool calls via Web3 RPC, parses results
5. Synthesizes final response with AI model

The agent maintains context across conversations, learning user preferences and wallet configurations over time.

## Quick start

```bash
pip install eth-agent

# Set up your RPC endpoint
export ETH_RPC_URL="https://eth-mainnet.g.alchemy.com/v2/YOUR_KEY"

# Run the agent
eth-agent chat

# Or use programmatically
from eth_agent import Agent

agent = Agent(rpc_url="https://eth-mainnet.g.alchemy.com/v2/YOUR_KEY")
result = agent.query("What's my USDC balance on mainnet?")
print(result)
```

## Tool examples

```python
# Portfolio analysis
agent.query("Show me all my DeFi positions and their current APY")

# Contract analysis
agent.query("Analyze 0x1F98431c8aD98523631AE4a59f267346ea31F984 for vulnerabilities")

# Transaction planning
agent.query("Bridge 1000 USDC from Ethereum to Arbitrum, find the cheapest route")

# DeFi operations
agent.query("Claim all pending staking rewards across my wallets")
```

## Multi-model support

eth-agent routes to the best model for each task:

| Task | Recommended Model | Why |
|------|------------------|-----|
| Chain-of-thought reasoning | Claude 3.5 Sonnet | Best at multi-step reasoning |
| Code/contract analysis | GPT-4o | Strong code understanding |
| Fast queries | Gemini Flash | Low latency, high throughput |
| Cost-efficient bulk ops | MiMo V2.5 | Excellent quality/cost ratio |

## Installation from source

```bash
git clone https://github.com/asbestos22/eth-agent.git
cd eth-agent
pip install -e ".[dev]"
```

## Contributing

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

MIT License — see [LICENSE](LICENSE) for details.
