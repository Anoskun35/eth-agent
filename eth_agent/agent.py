"""Core AI agent loop — reasoning + tool execution."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

from eth_agent.models.provider import ModelProvider, ModelRouter
from eth_agent.tools.chain import ChainTools
from eth_agent.tools.contract import ContractTools
from eth_agent.tools.defi import DeFiTools
from eth_agent.tools.portfolio import PortfolioTools
from eth_agent.tools.security import SecurityTools

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are eth-agent, an AI assistant specialized in Ethereum and EVM blockchain interactions.

You have access to tools for:
- Querying on-chain data (balances, transactions, blocks, gas)
- Analyzing smart contracts (ABI parsing, vulnerability detection)
- DeFi operations (swap quotes, lending, staking, LP management)
- Portfolio management (position tracking, yield analysis)
- Security scanning (reentrancy, overflow, access control checks)

When the user asks a question:
1. Break it down into the specific on-chain data needed
2. Use the appropriate tool to fetch that data
3. Analyze and present results in a clear, actionable format

Always explain what you're doing and why. If a transaction is involved, simulate it first.
Never execute transactions without explicit user confirmation."""


@dataclass
class AgentConfig:
    """Agent configuration."""
    rpc_url: str = "https://eth.llamarpc.com"
    api_key: str | None = None
    model: str = "claude-3-5-sonnet-20241022"
    max_iterations: int = 20
    temperature: float = 0.1
    chain_ids: list[int] = field(default_factory=lambda: [1])


@dataclass
class ToolCall:
    """Represents a tool invocation by the agent."""
    name: str
    args: dict[str, Any]
    result: Any = None
    error: str | None = None


@dataclass
class AgentResponse:
    """Final response from the agent."""
    text: str
    tool_calls: list[ToolCall]
    model_used: str
    tokens_consumed: int = 0


class Agent:
    """AI-powered Ethereum agent.

    Usage:
        agent = Agent(rpc_url="https://eth-mainnet.g.alchemy.com/v2/KEY")
        result = agent.query("What's my USDC balance?")
        print(result.text)
    """

    def __init__(self, config: AgentConfig | None = None, **kwargs):
        if config is None:
            config = AgentConfig(**kwargs)
        self.config = config

        # Initialize chain tools
        self.chain = ChainTools(rpc_url=config.rpc_url)
        self.contract = ContractTools(chain_tools=self.chain)
        self.defi = DeFiTools(chain_tools=self.chain)
        self.portfolio = PortfolioTools(chain_tools=self.chain)
        self.security = SecurityTools(chain_tools=self.chain, contract_tools=self.contract)

        # Initialize model router
        self.router = ModelRouter(default_model=config.model, api_key=config.api_key)

        # Build tool registry
        self.tools = {
            "query_balance": self.portfolio.get_balance,
            "query_balances": self.portfolio.get_balances,
            "query_transactions": self.chain.get_transactions,
            "get_block": self.chain.get_block,
            "get_gas_price": self.chain.get_gas_price,
            "analyze_contract": self.contract.analyze,
            "decode_function": self.contract.decode_function,
            "get_defi_positions": self.defi.get_positions,
            "get_swap_quote": self.defi.get_swap_quote,
            "scan_vulnerabilities": self.security.scan,
            "simulate_transaction": self.chain.simulate,
        }

        # Build tool schemas for the model
        self.tool_schemas = self._build_tool_schemas()

        # Conversation history
        self.history: list[dict[str, Any]] = []

    def _build_tool_schemas(self) -> list[dict]:
        """Build OpenAI-compatible tool schemas from registered tools."""
        schemas = [
            {
                "type": "function",
                "function": {
                    "name": "query_balance",
                    "description": "Get ETH or ERC-20 token balance for an address",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "address": {"type": "string", "description": "Ethereum address"},
                            "token": {"type": "string", "description": "Token address (omit for ETH)"},
                            "chain_id": {"type": "integer", "description": "Chain ID (default: 1)"},
                        },
                        "required": ["address"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "query_balances",
                    "description": "Get all token balances for an address",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "address": {"type": "string", "description": "Ethereum address"},
                            "chain_id": {"type": "integer", "description": "Chain ID (default: 1)"},
                        },
                        "required": ["address"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "query_transactions",
                    "description": "Get recent transactions for an address",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "address": {"type": "string", "description": "Ethereum address"},
                            "limit": {"type": "integer", "description": "Max transactions to return"},
                        },
                        "required": ["address"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_block",
                    "description": "Get block information by number or 'latest'",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "block_number": {"type": ["integer", "string"], "description": "Block number or 'latest'"},
                        },
                        "required": ["block_number"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_gas_price",
                    "description": "Get current gas price estimates",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "analyze_contract",
                    "description": "Analyze a smart contract — fetch ABI, identify functions, detect patterns",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "address": {"type": "string", "description": "Contract address"},
                            "chain_id": {"type": "integer", "description": "Chain ID"},
                        },
                        "required": ["address"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_defi_positions",
                    "description": "Get DeFi positions (lending, staking, LP) for an address",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "address": {"type": "string", "description": "Ethereum address"},
                            "protocol": {"type": "string", "description": "Specific protocol (aave, lido, uniswap)"},
                        },
                        "required": ["address"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_swap_quote",
                    "description": "Get a swap quote from DEX aggregators",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "token_in": {"type": "string", "description": "Input token address"},
                            "token_out": {"type": "string", "description": "Output token address"},
                            "amount": {"type": "string", "description": "Amount in smallest unit"},
                            "chain_id": {"type": "integer", "description": "Chain ID"},
                        },
                        "required": ["token_in", "token_out", "amount"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "scan_vulnerabilities",
                    "description": "Scan a smart contract for common vulnerabilities",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "address": {"type": "string", "description": "Contract address to scan"},
                        },
                        "required": ["address"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "simulate_transaction",
                    "description": "Simulate a transaction before execution",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "to": {"type": "string", "description": "Recipient address"},
                            "data": {"type": "string", "description": "Calldata (hex)"},
                            "value": {"type": "string", "description": "ETH value in wei"},
                            "from": {"type": "string", "description": "Sender address"},
                        },
                        "required": ["to"],
                    },
                },
            },
        ]
        return schemas

    def query(self, message: str) -> AgentResponse:
        """Process a natural language query through the agent loop.

        Args:
            message: Natural language request from user.

        Returns:
            AgentResponse with text answer and tool call history.
        """
        tool_calls: list[ToolCall] = []
        total_tokens = 0

        # Add user message to history
        self.history.append({"role": "user", "content": message})

        # Agent loop — reason and act
        for iteration in range(self.config.max_iterations):
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                *self.history,
            ]

            # Call the model
            response = self.router.complete(
                messages=messages,
                tools=self.tool_schemas,
                temperature=self.config.temperature,
            )
            total_tokens += response.get("usage", {}).get("total_tokens", 0)

            assistant_msg = response["choices"][0]["message"]

            # If no tool calls, we have the final answer
            if not assistant_msg.get("tool_calls"):
                final_text = assistant_msg.get("content", "")
                self.history.append({"role": "assistant", "content": final_text})
                return AgentResponse(
                    text=final_text,
                    tool_calls=tool_calls,
                    model_used=self.router.current_model,
                    tokens_consumed=total_tokens,
                )

            # Execute tool calls
            self.history.append(assistant_msg)

            for tc in assistant_msg["tool_calls"]:
                func_name = tc["function"]["name"]
                func_args = json.loads(tc["function"]["arguments"])

                tool_call = ToolCall(name=func_name, args=func_args)
                logger.info(f"Tool call: {func_name}({func_args})")

                try:
                    if func_name in self.tools:
                        result = self.tools[func_name](**func_args)
                        tool_call.result = result
                    else:
                        tool_call.error = f"Unknown tool: {func_name}"
                except Exception as e:
                    tool_call.error = str(e)
                    logger.error(f"Tool error: {func_name}: {e}")

                tool_calls.append(tool_call)

                # Add tool result to history
                self.history.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": json.dumps(tool_call.result if not tool_call.error else {"error": tool_call.error}),
                })

        # Max iterations reached
        return AgentResponse(
            text="I've reached the maximum number of reasoning steps. Here's what I found so far.",
            tool_calls=tool_calls,
            model_used=self.router.current_model,
            tokens_consumed=total_tokens,
        )

    def clear_history(self):
        """Reset conversation history."""
        self.history.clear()
