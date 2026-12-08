import os
from google import genai
from google.genai import types

from providers.base import (
    LLMProvider,
    LLMResponse,
    ToolCall,
    ToolDefinition,
    ToolResult,
)


class GeminiProvider(LLMProvider):
    """Google Gemini chat provider using the official google-genai SDK."""

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
    ):
        self.model = model or os.getenv("GEMINI_MODEL") or "gemini-2.5-flash"
        key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key:
            raise ValueError(
                "Missing Gemini API key. Set GEMINI_API_KEY in your .env file."
            )
        self._client = genai.Client(api_key=key)
        self._history: list[types.Content] = []

    def reset(self) -> None:
        self._history.clear()

    def send_message(
        self,
        text: str,
        tools: list[ToolDefinition],
        system_prompt: str | None = None,
    ) -> LLMResponse:
        self._history.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=text)],
            )
        )
        return self._generate(tools=tools, system_prompt=system_prompt)

    def send_tool_results(
        self,
        results: list[ToolResult],
        tools: list[ToolDefinition],
        system_prompt: str | None = None,
    ) -> LLMResponse:
        parts = [
            types.Part.from_function_response(
                name=result.name,
                response=(
                    {"error": result.content}
                    if result.is_error
                    else {"result": result.content}
                ),
                id=result.call_id,
            )
            for result in results
        ]
        self._history.append(types.Content(role="user", parts=parts))
        return self._generate(tools=tools, system_prompt=system_prompt)

    def _build_config(
        self,
        tools: list[ToolDefinition],
        system_prompt: str | None,
    ) -> types.GenerateContentConfig:
        gemini_tools = None
        if tools:
            declarations = [
                types.FunctionDeclaration(
                    name=t.name,
                    description=t.description,
                    parameters_json_schema=t.input_schema,
                )
                for t in tools
            ]
            gemini_tools = [types.Tool(function_declarations=declarations)]

        return types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=gemini_tools,
        )

    def _generate(
        self,
        tools: list[ToolDefinition],
        system_prompt: str | None,
    ) -> LLMResponse:
        config = self._build_config(tools, system_prompt)
        response = self._client.models.generate_content(
            model=self.model,
            contents=self._history,
            config=config,
        )

        if not response.candidates or not response.candidates[0].content:
            return LLMResponse(text="")

        model_content = response.candidates[0].content
        self._history.append(model_content)

        text_parts: list[str] = []
        tool_calls: list[ToolCall] = []

        for part in model_content.parts or []:
            if part.text and not part.thought:
                text_parts.append(part.text)
            elif part.function_call:
                fc = part.function_call
                tool_calls.append(
                    ToolCall(
                        id=fc.id,
                        name=fc.name or "",
                        arguments=dict(fc.args or {}),
                    )
                )

        return LLMResponse(
            text="\n".join(text_parts).strip(),
            tool_calls=tool_calls,
        )
