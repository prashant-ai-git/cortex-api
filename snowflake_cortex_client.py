"""Shared helpers for Snowflake Cortex REST API calls."""

from __future__ import annotations

import time
from typing import Any

import requests

from config import ACCOUNT_URL, DATABASE, ROLE, SCHEMA, WAREHOUSE, get_pat_token


def snowflake_headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {get_pat_token()}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Snowflake-Authorization-Token-Type": "PROGRAMMATIC_ACCESS_TOKEN",
        "User-Agent": "cortex-api-client/1.0",
    }


def post_json(url: str, payload: dict[str, Any], timeout: int = 120) -> dict[str, Any]:
    response = requests.post(
        url,
        headers=snowflake_headers(),
        json=payload,
        timeout=timeout,
    )
    if not response.ok:
        raise RuntimeError(f"HTTP {response.status_code} for {url}: {response.text}")
    return response.json()


def get_json(url: str, timeout: int = 120) -> dict[str, Any]:
    response = requests.get(url, headers=snowflake_headers(), timeout=timeout)
    if not response.ok:
        raise RuntimeError(f"HTTP {response.status_code} for {url}: {response.text}")
    return response.json()


def query_cortex_search_rest(
    database: str,
    schema: str,
    service_name: str,
    query: str,
    columns: list[str] | None = None,
    filter_obj: dict[str, Any] | None = None,
    limit: int = 10,
    scoring_config: dict[str, Any] | None = None,
    scoring_profile: str | None = None,
    experimental: dict[str, Any] | None = None,
) -> dict[str, Any]:
    url = (
        f"{ACCOUNT_URL}/api/v2/databases/{database}/schemas/{schema}"
        f"/cortex-search-services/{service_name}:query"
    )
    payload: dict[str, Any] = {"query": query, "limit": limit}
    if columns:
        payload["columns"] = columns
    if filter_obj:
        payload["filter"] = filter_obj
    if scoring_config:
        payload["scoring_config"] = scoring_config
    if scoring_profile:
        payload["scoring_profile"] = scoring_profile
    if experimental:
        payload["experimental"] = experimental

    data = post_json(url, payload)
    results = data.get("results", [])
    return {
        "request_id": data.get("request_id"),
        "query_id": data.get("query_id"),
        "results": results,
        "count": len(results),
    }


def ask_cortex_analyst(
    question: str,
    semantic_view: str | None = None,
    semantic_model_file: str | None = None,
    stream: bool = False,
) -> dict[str, Any]:
    url = f"{ACCOUNT_URL}/api/v2/cortex/analyst/message"
    payload: dict[str, Any] = {
        "messages": [
            {
                "role": "user",
                "content": [{"type": "text", "text": question}],
            }
        ],
        "stream": stream,
    }

    if semantic_view:
        payload["semantic_view"] = semantic_view
    elif semantic_model_file:
        payload["semantic_model_file"] = semantic_model_file
    else:
        raise ValueError("Provide semantic_view or semantic_model_file")

    return post_json(url, payload)


def parse_analyst_response(response: dict[str, Any]) -> dict[str, Any]:
    output: dict[str, Any] = {
        "request_id": response.get("request_id"),
        "text_parts": [],
        "sql": None,
        "suggestions": [],
        "warnings": [w.get("message") for w in response.get("warnings", [])],
        "metadata": response.get("response_metadata"),
    }

    for block in response.get("message", {}).get("content", []):
        block_type = block.get("type")
        if block_type == "text":
            output["text_parts"].append(block.get("text", ""))
        elif block_type == "sql":
            output["sql"] = block.get("statement")
        elif block_type == "suggestion":
            output["suggestions"].extend(block.get("suggestions", []))

    return output


def execute_sql_via_rest(
    sql: str,
    warehouse: str = WAREHOUSE,
    database: str = DATABASE,
    schema: str = SCHEMA,
    role: str = ROLE,
    timeout: int = 60,
) -> dict[str, Any]:
    url = f"{ACCOUNT_URL}/api/v2/statements"
    payload = {
        "statement": sql,
        "timeout": timeout,
        "warehouse": warehouse,
        "database": database,
        "schema": schema,
        "role": role,
    }
    result = post_json(url, payload)

    if "statementHandle" in result and result.get("code") != "090001":
        handle = result["statementHandle"]
        status_url = f"{ACCOUNT_URL}/api/v2/statements/{handle}"
        while True:
            result = get_json(status_url)
            if result.get("code") == "090001":
                time.sleep(1)
                continue
            break

    return result


def mcp_request(
    database: str,
    schema: str,
    server_name: str,
    method: str,
    params: dict[str, Any] | None = None,
    req_id: int = 1,
) -> dict[str, Any]:
    url = (
        f"{ACCOUNT_URL}/api/v2/databases/{database}/schemas/{schema}"
        f"/mcp-servers/{server_name}"
    )
    payload: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params:
        payload["params"] = params

    response = requests.post(
        url,
        headers=snowflake_headers(),
        json=payload,
        timeout=120,
    )
    if not response.ok:
        raise RuntimeError(f"HTTP {response.status_code} for MCP {method}: {response.text}")

    body = response.json()
    if "error" in body:
        raise RuntimeError(f"MCP error for {method}: {body['error']}")
    return body.get("result", {})
