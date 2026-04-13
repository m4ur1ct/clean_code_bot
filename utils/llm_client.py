"""Modular LLM clients for OpenAI and Groq (OpenAI-compatible)."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any, Final, Literal

from dotenv import load_dotenv
from openai import OpenAI

ProviderName = Literal["openai", "groq"]

_DEFAULT_OPENAI_MODEL: Final[str] = "gpt-4o-mini"
_DEFAULT_GROQ_MODEL: Final[str] = "llama-3.3-70b-versatile"
_GROQ_BASE_URL: Final[str] = "https://api.groq.com/openai/v1"


class LLMClient(ABC):
    """Abstract LLM client."""

    @abstractmethod
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Return assistant text for the given prompts."""


class OpenAIClient(LLMClient):
    """OpenAI Chat Completions API."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
    ) -> None:
        load_dotenv()
        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY is not set")
        self._model = model or os.getenv("OPENAI_MODEL", _DEFAULT_OPENAI_MODEL)
        kwargs: dict[str, Any] = {"api_key": key}
        if base_url:
            kwargs["base_url"] = base_url
        self._client = OpenAI(**kwargs)

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        choice = response.choices[0]
        content = choice.message.content
        if not content:
            raise RuntimeError("Empty completion from OpenAI")
        return content


class GroqClient(LLMClient):
    """Groq via OpenAI-compatible endpoint."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        load_dotenv()
        key = api_key or os.getenv("GROQ_API_KEY")
        if not key:
            raise ValueError("GROQ_API_KEY is not set")
        self._model = model or os.getenv("GROQ_MODEL", _DEFAULT_GROQ_MODEL)
        self._client = OpenAI(api_key=key, base_url=_GROQ_BASE_URL)

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        choice = response.choices[0]
        content = choice.message.content
        if not content:
            raise RuntimeError("Empty completion from Groq")
        return content


def create_llm_client(
    provider: ProviderName,
    *,
    model: str | None = None,
) -> LLMClient:
    """
    Factory for LLM clients based on provider name and environment variables.

    Args:
        provider: ``openai`` or ``groq``.
        model: Optional model override; otherwise read from env defaults.

    Returns:
        Configured :class:`LLMClient` instance.
    """
    if provider == "openai":
        return OpenAIClient(model=model)
    if provider == "groq":
        return GroqClient(model=model)
    raise ValueError(f"Unknown provider: {provider}")
