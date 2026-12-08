import json

from mcp.types import TextContent

from mcp_client import MCPClient
from providers.base import LLMProvider, ToolCall, ToolDefinition, ToolResult

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful assistant connected to a document MCP server. "
    "Use the available tools when you need to list, read, or edit documents. "
    "If a document's contents are already provided in the message context, "
    "you do not need to call a tool to read it again."
)


class MCPChat:
    """Provider-agnostic chat loop connecting any LLMProvider to an MCPClient."""

    def __init__(
        self,
        provider: LLMProvider,
        mcp_client: MCPClient,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    ):
        self.provider = provider
        self.mcp_client = mcp_client
        self.system_prompt = system_prompt

    async def ask(self, user_input: str) -> str:
        """Send a user query through the LLM <-> MCP tool loop and return the final answer."""
        # 1. Discover available tools from the MCP server
        tools = await self._get_tool_definitions()

        # 2. Optional: resolve any @doc_id mentions using MCP Resources
        prompt = await self._attach_mentioned_resources(user_input)

        # 3. Ask the LLM provider
        response = self.provider.send_message(prompt, tools, self.system_prompt)

        # 4. Tool-calling loop: execute requested MCP tools until the model gives a final answer
        while response.tool_calls:
            results: list[ToolResult] = []
            for call in response.tool_calls:
                print(f"  [MCP tool] {call.name}({json.dumps(call.arguments)})")
                results.append(await self._execute_tool(call))

            response = self.provider.send_tool_results(results, tools, self.system_prompt)

        return response.text

    def reset(self) -> None:
        self.provider.reset()

    async def _get_tool_definitions(self) -> list[ToolDefinition]:
        mcp_tools = await self.mcp_client.list_tools()
        return [
            ToolDefinition(
                name=tool.name,
                description=tool.description or "",
                input_schema=tool.input_schema,
            )
            for tool in mcp_tools
        ]

    async def _execute_tool(self, call: ToolCall) -> ToolResult:
        try:
            mcp_result = await self.mcp_client.call_tool(call.name, call.arguments)
            text_items = [
                item.text for item in mcp_result.content if isinstance(item, TextContent)
            ]
            content = "\n".join(text_items) if text_items else "(empty result)"
            return ToolResult(
                call_id=call.id,
                name=call.name,
                content=content,
                is_error=bool(mcp_result.is_error),
            )
        except Exception as exc:
            return ToolResult(
                call_id=call.id,
                name=call.name,
                content=f"Error executing '{call.name}': {exc}",
                is_error=True,
            )

    async def _attach_mentioned_resources(self, query: str) -> str:
        """If the user mentions @doc_id, fetch it via MCP Resource and attach as context."""
        mentions = [word[1:].rstrip(".,!?:;") for word in query.split() if word.startswith("@")]
        if not mentions:
            return query

        doc_ids = await self.mcp_client.read_resource("docs://documents")
        attached: list[str] = []
        for doc_id in doc_ids:
            if doc_id in mentions:
                print(f"  [MCP resource] docs://documents/{doc_id}")
                content = await self.mcp_client.read_resource(f"docs://documents/{doc_id}")
                attached.append(f'<document id="{doc_id}">\n{content}\n</document>')

        if not attached:
            return query

        context = "\n\n".join(attached)
        return f"Context from MCP resources:\n{context}\n\nUser question:\n{query}"
