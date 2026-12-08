from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolDefinition:
    """Provider-agnostic schema for a tool exposed by an MCP server."""

    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass
class ToolCall:
    """A tool invocation requested by the LLM."""

    name: str
    arguments: dict[str, Any]
    id: str | None = None


@dataclass
class ToolResult:
    """The result of executing a tool call on an MCP server."""

    name: str
    content: str
    call_id: str | None = None
    is_error: bool = False


@dataclass
class LLMResponse:
    """Normalized response returned by any LLM provider."""

    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


class LLMProvider(ABC):
    """Interface that any LLM provider must implement to work with MCPChat.

    Each provider manages its own native conversation history internally so
    the rest of the application stays completely provider-agnostic.
    """

    @abstractmethod
    def send_message(
        self,
        text: str,
        tools: list[ToolDefinition],
        system_prompt: str | None = None,
    ) -> LLMResponse:
        """Send a user message and return the model's response."""

    @abstractmethod
    def send_tool_results(
        self,
        results: list[ToolResult],
        tools: list[ToolDefinition],
        system_prompt: str | None = None,
    ) -> LLMResponse:
        """Send MCP tool results back to the model and return its next response."""

    def reset(self) -> None:
        """Clear conversation history (optional for subclasses to override)."""
