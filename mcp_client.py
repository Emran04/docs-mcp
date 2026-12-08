import asyncio
import json
import sys
from contextlib import AsyncExitStack
from typing import Any

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client


class MCPClient:
    """Minimal stdio MCP client for discovering and calling server tools & resources."""

    def __init__(self, command: str, args: list[str], env: dict[str, str] | None = None):
        self._command = command
        self._args = args
        self._env = env
        self._session: ClientSession | None = None
        self._exit_stack = AsyncExitStack()

    async def connect(self) -> None:
        server_params = StdioServerParameters(
            command=self._command,
            args=self._args,
            env=self._env,
        )
        read_stream, write_stream = await self._exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        self._session = await self._exit_stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )
        await self._session.initialize()

    def session(self) -> ClientSession:
        if self._session is None:
            raise ConnectionError("MCPClient is not connected. Use 'async with MCPClient(...)'.")
        return self._session

    async def list_tools(self) -> list[types.Tool]:
        result = await self.session().list_tools()
        return result.tools

    async def call_tool(
        self, tool_name: str, tool_input: dict[str, Any]
    ) -> types.CallToolResult:
        return await self.session().call_tool(tool_name, tool_input)

    async def read_resource(self, uri: str) -> Any:
        result = await self.session().read_resource(uri)
        resource = result.contents[0]
        if isinstance(resource, types.TextResourceContents):
            if resource.mime_type == "application/json":
                return json.loads(resource.text)
            return resource.text
        return resource

    async def cleanup(self) -> None:
        await self._exit_stack.aclose()
        self._session = None

    async def __aenter__(self) -> "MCPClient":
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.cleanup()


async def _demo() -> None:
    """Quick standalone test: python mcp_client.py"""
    async with MCPClient(command=sys.executable, args=["mcp_server.py"]) as client:
        tools = await client.list_tools()
        print("Tools:", [t.name for t in tools])

        docs = await client.read_resource("docs://documents")
        print("Documents resource:", docs)


if __name__ == "__main__":
    asyncio.run(_demo())
