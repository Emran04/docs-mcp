import asyncio
import os
import sys

from dotenv import load_dotenv

from chat import MCPChat
from mcp_client import MCPClient
from providers import create_provider

load_dotenv()


async def main() -> None:
    # Swap providers anytime via LLM_PROVIDER in .env (default: gemini)
    provider_name = os.getenv("LLM_PROVIDER", "gemini")
    model = os.getenv("LLM_MODEL") or None
    provider = create_provider(provider_name, model=model)

    # Launch the local MCP server as a child process over stdio
    async with MCPClient(command=sys.executable, args=["mcp_server.py"]) as mcp_client:
        tools = await mcp_client.list_tools()
        docs = await mcp_client.read_resource("docs://documents")

        print(f"Provider : {provider_name} ({getattr(provider, 'model', 'default')})")
        print(f"MCP Tools: {[t.name for t in tools]}")
        print(f"MCP Docs : {docs}")
        print("Tip: mention @plan.md to load a resource, or type 'reset' / 'quit'.")

        chat = MCPChat(provider=provider, mcp_client=mcp_client)

        while True:
            try:
                user_input = (await asyncio.to_thread(input, "\nYou > ")).strip()
            except (EOFError, KeyboardInterrupt):
                print("\nBye!")
                break

            if not user_input:
                continue
            if user_input.lower() in {"quit", "exit"}:
                break
            if user_input.lower() == "reset":
                chat.reset()
                print("Conversation cleared.")
                continue

            answer = await chat.ask(user_input)
            print(f"\nAssistant > {answer}")


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(main())
