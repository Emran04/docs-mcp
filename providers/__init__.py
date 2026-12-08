from providers.base import (
    LLMProvider,
    LLMResponse,
    ToolCall,
    ToolDefinition,
    ToolResult,
)
from providers.gemini import GeminiProvider

# Register new providers here (e.g. "openai": OpenAIProvider) to swap easily.
PROVIDERS: dict[str, type[LLMProvider]] = {
    "gemini": GeminiProvider,
}


def create_provider(name: str = "gemini", **kwargs) -> LLMProvider:
    """Instantiate a registered LLM provider by name."""
    key = name.strip().lower()
    if key not in PROVIDERS:
        available = ", ".join(sorted(PROVIDERS))
        raise ValueError(f"Unknown provider '{name}'. Available: {available}")
    return PROVIDERS[key](**kwargs)


__all__ = [
    "LLMProvider",
    "LLMResponse",
    "ToolCall",
    "ToolDefinition",
    "ToolResult",
    "GeminiProvider",
    "PROVIDERS",
    "create_provider",
]
