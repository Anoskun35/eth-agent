"""Multi-model routing — Claude, GPT, Gemini, MiMo."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class ModelRouter:
    """Routes requests to the appropriate AI model based on task type."""

    PROVIDERS = {
        "claude": {
            "base_url": "https://api.anthropic.com/v1/messages",
            "api_key_env": "ANTHROPIC_API_KEY",
        },
        "openai": {
            "base_url": "https://api.openai.com/v1/chat/completions",
            "api_key_env": "OPENAI_API_KEY",
        },
        "gemini": {
            "base_url": "https://generativelanguage.googleapis.com/v1beta/models",
            "api_key_env": "GOOGLE_API_KEY",
        },
        "openrouter": {
            "base_url": "https://openrouter.ai/api/v1/chat/completions",
            "api_key_env": "OPENROUTER_API_KEY",
        },
    }

    def __init__(self, default_model: str = "claude-3-5-sonnet-20241022", api_key: str | None = None):
        self.default_model = default_model
        self.current_model = default_model
        self.api_key = api_key

    def complete(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        """Send a completion request to the model.

        Returns OpenAI-compatible response format.
        """
        # Detect provider from model name
        provider = self._detect_provider(self.current_model)

        if provider == "anthropic":
            return self._call_anthropic(messages, tools, temperature)
        else:
            return self._call_openai_compatible(messages, tools, temperature)

    def _detect_provider(self, model: str) -> str:
        """Detect which provider to use based on model name."""
        model_lower = model.lower()
        if "claude" in model_lower or "anthropic" in model_lower:
            return "anthropic"
        elif "gemini" in model_lower:
            return "google"
        elif "mimo" in model_lower:
            return "xiaomi"
        elif "gpt" in model_lower or "o1" in model_lower or "o3" in model_lower:
            return "openai"
        elif "deepseek" in model_lower:
            return "deepseek"
        else:
            return "openai"  # Default to OpenAI-compatible

    def _call_anthropic(self, messages: list[dict], tools: list[dict] | None, temperature: float) -> dict:
        """Call Anthropic Claude API."""
        api_key = self.api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            raise ValueError("Anthropic API key not found. Set ANTHROPIC_API_KEY env var.")

        # Convert messages to Anthropic format
        system_msg = ""
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            elif msg["role"] in ("user", "assistant"):
                anthropic_messages.append({"role": msg["role"], "content": msg.get("content", "")})
            elif msg["role"] == "tool":
                anthropic_messages.append({
                    "role": "user",
                    "content": [{"type": "tool_result", "tool_use_id": msg.get("tool_call_id", ""), "content": msg.get("content", "")}],
                })

        payload = {
            "model": self.current_model,
            "max_tokens": 4096,
            "temperature": temperature,
            "messages": anthropic_messages,
        }
        if system_msg:
            payload["system"] = system_msg
        if tools:
            # Convert OpenAI tool format to Anthropic format
            anthropic_tools = []
            for t in tools:
                if t.get("type") == "function":
                    anthropic_tools.append({
                        "name": t["function"]["name"],
                        "description": t["function"].get("description", ""),
                        "input_schema": t["function"].get("parameters", {}),
                    })
            payload["tools"] = anthropic_tools

        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

        with httpx.Client(timeout=120) as client:
            resp = client.post(self.PROVIDERS["claude"]["base_url"], json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        # Convert Anthropic response to OpenAI format
        content = ""
        tool_calls = []
        for block in data.get("content", []):
            if block["type"] == "text":
                content += block["text"]
            elif block["type"] == "tool_use":
                tool_calls.append({
                    "id": block["id"],
                    "type": "function",
                    "function": {
                        "name": block["name"],
                        "arguments": json.dumps(block["input"]),
                    },
                })

        return {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": content or None,
                    "tool_calls": tool_calls if tool_calls else None,
                }
            }],
            "usage": {
                "total_tokens": data.get("usage", {}).get("input_tokens", 0) + data.get("usage", {}).get("output_tokens", 0),
            },
        }

    def _call_openai_compatible(self, messages: list[dict], tools: list[dict] | None, temperature: float) -> dict:
        """Call OpenAI-compatible API (works with most providers)."""
        api_key = self.api_key or os.environ.get("OPENAI_API_KEY", os.environ.get("OPENROUTER_API_KEY", ""))

        # Route to OpenRouter for non-OpenAI models
        base_url = "https://api.openai.com/v1/chat/completions"
        if not api_key or api_key.startswith("sk-or-"):
            base_url = "https://openrouter.ai/api/v1/chat/completions"
            api_key = api_key or os.environ.get("OPENROUTER_API_KEY", "")

        if not api_key:
            raise ValueError("No API key found. Set OPENAI_API_KEY or OPENROUTER_API_KEY.")

        payload = {
            "model": self.current_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 4096,
        }
        if tools:
            payload["tools"] = tools

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        with httpx.Client(timeout=120) as client:
            resp = client.post(base_url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()

    def set_model(self, model: str):
        """Switch to a different model."""
        self.current_model = model
        logger.info(f"Switched to model: {model}")
