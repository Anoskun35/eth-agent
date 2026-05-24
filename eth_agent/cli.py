"""CLI interface for eth-agent."""

from __future__ import annotations

import argparse
import os
import sys

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from eth_agent.agent import Agent, AgentConfig

console = Console()


def main():
    parser = argparse.ArgumentParser(
        prog="eth-agent",
        description="AI-powered Ethereum toolkit — natural language blockchain interface",
    )
    subparsers = parser.add_subparsers(dest="command")

    # Chat command
    chat_parser = subparsers.add_parser("chat", help="Start an interactive chat session")
    chat_parser.add_argument("--rpc-url", default=os.environ.get("ETH_RPC_URL", "https://eth.llamarpc.com"))
    chat_parser.add_argument("--model", default="claude-3-5-sonnet-20241022")
    chat_parser.add_argument("--api-key", default=None)

    # Query command
    query_parser = subparsers.add_parser("query", help="Run a single query")
    query_parser.add_argument("message", help="Natural language query")
    query_parser.add_argument("--rpc-url", default=os.environ.get("ETH_RPC_URL", "https://eth.llamarpc.com"))
    query_parser.add_argument("--model", default="claude-3-5-sonnet-20241022")
    query_parser.add_argument("--api-key", default=None)

    # Version
    subparsers.add_parser("version", help="Show version")

    args = parser.parse_args()

    if args.command == "version":
        from eth_agent import __version__
        console.print(f"eth-agent v{__version__}")
        return

    if args.command in ("chat", "query"):
        config = AgentConfig(
            rpc_url=args.rpc_url,
            model=args.model,
            api_key=args.api_key,
        )
        agent = Agent(config=config)

        if args.command == "query":
            result = agent.query(args.message)
            console.print(Panel(Markdown(result.text), title="eth-agent", border_style="green"))
            if result.tool_calls:
                console.print(f"\n[dim]Tools used: {len(result.tool_calls)} | Model: {result.model_used} | Tokens: {result.tokens_consumed}[/dim]")
            return

        # Interactive chat
        console.print(Panel(
            "AI-powered Ethereum toolkit\n"
            "Type your questions in natural language.\n"
            "Type 'quit' or 'exit' to stop.",
            title="eth-agent",
            border_style="green",
        ))

        while True:
            try:
                user_input = Prompt.ask("\n[bold blue]You[/bold blue]")
                if user_input.lower() in ("quit", "exit", "q"):
                    break

                result = agent.query(user_input)
                console.print(f"\n[bold green]eth-agent[/bold green]")
                console.print(Markdown(result.text))

                if result.tool_calls:
                    console.print(f"\n[dim]Tools: {len(result.tool_calls)} | Model: {result.model_used} | Tokens: {result.tokens_consumed}[/dim]")

            except KeyboardInterrupt:
                break
            except EOFError:
                break

        console.print("\n[dim]Session ended.[/dim]")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
