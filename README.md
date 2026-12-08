# Simple MCP Project

A minimal, easy-to-read Model Context Protocol (MCP) project using **Google Gemini**, designed so you can understand every piece of MCP and swap LLM providers cleanly.

## Architecture

```
main.py ──▶ chat.py (MCPChat)
               ├──▶ providers/ (LLMProvider ──▶ GeminiProvider)
               └──▶ mcp_client.py (MCPClient) ◀──stdio──▶ mcp_server.py (FastMCP)
```

| File | Responsibility |
| --- | --- |
| `mcp_server.py` | Exposes **Resources** (`docs://documents`) and **Tools** (`list_documents`, `read_doc_contents`, `edit_document`) over stdio. |
| `mcp_client.py` | Spawns the server and speaks MCP (`list_tools`, `call_tool`, `read_resource`). |
| `chat.py` | Provider-agnostic agent loop: fetches MCP tools, calls the LLM, executes requested MCP tools, and returns tool results to the LLM. |
| `providers/base.py` | Small provider interface (`LLMProvider`) plus neutral data classes (`ToolDefinition`, `ToolCall`, `ToolResult`, `LLMResponse`). |
| `providers/gemini.py` | Gemini implementation using `google-genai`. |
| `providers/__init__.py` | Provider registry and `create_provider()` factory. |
| `main.py` | Simple terminal chat entry point. |

## Setup & Run

1. Copy `.env.example` to `.env` (or add `GEMINI_API_KEY` to your existing `.env`):
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your-gemini-api-key
   GEMINI_MODEL=gemini-2.5-flash
   ```
2. Test the MCP client + server standalone (no API key needed):
   ```bash
   uv run mcp_client.py
   ```
3. Run the chat app:
   ```bash
   uv run main.py
   ```

## How to Swap to Another Provider Later

`chat.py`, `mcp_client.py`, `mcp_server.py`, and `main.py` contain **no provider-specific code**. To add OpenAI, Claude, or Ollama:

1. Create a new file in `providers/` (e.g., `providers/openai.py`) implementing `LLMProvider` (`send_message` and `send_tool_results`).
2. Register it in `PROVIDERS` inside `providers/__init__.py`.
3. Set `LLM_PROVIDER=openai` in `.env`.
