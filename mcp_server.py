from fastmcp import FastMCP
from pydantic import Field

mcp = FastMCP("DocumentMCP")

# Simple in-memory document store used to demonstrate MCP Resources and Tools.
docs = {
    "deposition.md": "This deposition covers the testimony of Angela Smith, P.E.",
    "report.pdf": "The report details the state of a 20m condenser tower.",
    "financials.docx": "These financials outline the project's budget and expenditures.",
    "outlook.pdf": "This document presents the projected future performance of the system.",
    "plan.md": "The plan outlines the steps for the project's implementation.",
    "spec.txt": "These specifications define the technical requirements for the equipment.",
}


# --- MCP Resources (read-only data addressed by URI) ---


@mcp.resource("docs://documents", mime_type="application/json")
def list_documents_resource() -> list[str]:
    """List the IDs of all available documents."""
    return list(docs.keys())


@mcp.resource("docs://documents/{doc_id}")
def get_document_resource(doc_id: str) -> str:
    """Return the contents of a document by ID."""
    if doc_id not in docs:
        raise ValueError(f"Document '{doc_id}' not found.")
    return docs[doc_id]


# --- MCP Tools (actions the LLM can decide to call) ---


@mcp.tool(
    name="list_documents",
    description="List the IDs of all available documents.",
)
def list_documents() -> list[str]:
    return list(docs.keys())


@mcp.tool(
    name="read_doc_contents",
    description="Read the contents of a document and return it as a string.",
)
def read_document(
    doc_id: str = Field(description="ID of the document to read"),
) -> str:
    if doc_id not in docs:
        raise ValueError(f"Document '{doc_id}' not found.")
    return docs[doc_id]


@mcp.tool(
    name="edit_document",
    description="Edit a document by replacing an exact substring with new text.",
)
def edit_document(
    doc_id: str = Field(description="ID of the document to edit"),
    old_str: str = Field(description="Exact text to replace, including whitespace"),
    new_str: str = Field(description="New text to insert in place of old_str"),
) -> str:
    if doc_id not in docs:
        raise ValueError(f"Document '{doc_id}' not found.")
    if old_str not in docs[doc_id]:
        raise ValueError(f"Text '{old_str}' not found in '{doc_id}'.")

    docs[doc_id] = docs[doc_id].replace(old_str, new_str, 1)
    return f"Updated '{doc_id}'."


if __name__ == "__main__":
    mcp.run(transport="stdio", show_banner=False)
