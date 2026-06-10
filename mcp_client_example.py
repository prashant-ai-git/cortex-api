"""Interact with a Snowflake-managed MCP server (tools/list and tools/call)."""

from __future__ import annotations

import json

from config import DATABASE, MCP_SERVER_NAME, SCHEMA, SEARCH_SERVICE
from snowflake_cortex_client import mcp_request


def main() -> None:
    print(f"MCP server: {DATABASE}.{SCHEMA}.{MCP_SERVER_NAME}")

    print("\n=== MCP initialize ===")
    init_result = mcp_request(
        DATABASE,
        SCHEMA,
        MCP_SERVER_NAME,
        "initialize",
        {"protocolVersion": "2025-11-25"},
        req_id=1,
    )
    print(json.dumps(init_result, indent=2, default=str))

    print("\n=== MCP tools/list ===")
    tools_result = mcp_request(
        DATABASE,
        SCHEMA,
        MCP_SERVER_NAME,
        "tools/list",
        req_id=2,
    )
    tool_names = [tool["name"] for tool in tools_result.get("tools", [])]
    print(f"Available tools: {tool_names}")
    print(json.dumps(tools_result, indent=2, default=str))

    if not tool_names:
        print("\nNo tools found. Create an MCP server in Snowflake first.")
        return

    # Adjust tool name to match your MCP server configuration.
    search_tool = tool_names[0]
    print(f"\n=== MCP tools/call ({search_tool}) ===")
    search_result = mcp_request(
        DATABASE,
        SCHEMA,
        MCP_SERVER_NAME,
        "tools/call",
        {
            "name": search_tool,
            "arguments": {
                "query": "employee handbook remote work",
                "limit": 3,
            },
        },
        req_id=3,
    )
    print(json.dumps(search_result, indent=2, default=str))

    # Example Analyst tool call — uncomment and set the correct tool name.
    # analyst_tool = "revenue-analyst"
    # print(f"\n=== MCP tools/call ({analyst_tool}) ===")
    # analyst_result = mcp_request(
    #     DATABASE, SCHEMA, MCP_SERVER_NAME, "tools/call",
    #     {"name": analyst_tool, "arguments": {"message": "Top 5 products by revenue"}},
    #     req_id=4,
    # )
    # print(json.dumps(analyst_result, indent=2, default=str))


if __name__ == "__main__":
    main()
