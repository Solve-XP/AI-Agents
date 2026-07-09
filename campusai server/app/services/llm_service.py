"""
Shared Ollama LLM service.

Exactly one instance of this service is used by every agent. Agents
differentiate behavior via their own system prompts, not via separate
LLM service instances.
"""
import logging
from collections.abc import Iterator

from langchain_ollama import ChatOllama
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """Thin wrapper around langchain_ollama.ChatOllama shared by all agents."""

    def __init__(self) -> None:
        self._model_name = settings.ollama_chat_model
        self._base_url = settings.ollama_base_url
        self._client = ChatOllama(
            model=self._model_name,
            base_url=self._base_url,
            temperature=0.2,
        )

    def _build_messages(
        self, system_prompt: str, user_message: str, history: list[dict] | None = None
    ) -> list:
        messages: list = [SystemMessage(content=system_prompt)]
        for turn in history or []:
            if turn.get("role") == "user":
                messages.append(HumanMessage(content=turn["content"]))
            elif turn.get("role") == "assistant":
                messages.append(AIMessage(content=turn["content"]))
        messages.append(HumanMessage(content=user_message))
        return messages

    def generate(
        self, system_prompt: str, user_message: str, history: list[dict] | None = None
    ) -> str:
        """Generate a full (non-streamed) response."""
        messages = self._build_messages(system_prompt, user_message, history)
        try:
            result = self._client.invoke(messages)
            return result.content
        except Exception as exc:  # pragma: no cover - depends on live Ollama server
            logger.error("LLM generation failed: %s", exc)
            return (
                "I'm temporarily unable to reach the language model service. "
                "Please ensure Ollama is running and try again."
            )

    def stream(
        self, system_prompt: str, user_message: str, history: list[dict] | None = None
    ) -> Iterator[str]:
        """Yield response chunks as they are generated."""
        messages = self._build_messages(system_prompt, user_message, history)
        try:
            for chunk in self._client.stream(messages):
                if chunk.content:
                    yield chunk.content
        except Exception as exc:  # pragma: no cover
            logger.error("LLM streaming failed: %s", exc)
            yield (
                "I'm temporarily unable to reach the language model service. "
                "Please ensure Ollama is running and try again."
            )


# Singleton instance shared by all agents
llm_service = LLMService()
