"""End-to-end demo: test connection, Cortex Search, and Cortex Analyst."""

from __future__ import annotations

import json
import sys

from config import DATABASE, SCHEMA, SEARCH_SERVICE, SEMANTIC_VIEW
from snowflake_cortex_client import (
    ask_cortex_analyst,
    parse_analyst_response,
    query_cortex_search_rest,
)


def run_connection_test() -> None:
    print("=" * 60)
    print("STEP 1: Test Snowflake connection")
    print("=" * 60)
    import test_connection

    test_connection.main()


def run_search_demo() -> None:
    print("\n" + "=" * 60)
    print("STEP 2: Cortex Search")
    print("=" * 60)
    query = "employee handbook remote work"
    print(f"Service: {DATABASE}.{SCHEMA}.{SEARCH_SERVICE}")
    print(f"Query:   {query}")

    result = query_cortex_search_rest(
        database=DATABASE,
        schema=SCHEMA,
        service_name=SEARCH_SERVICE,
        query=query,
        limit=3,
    )
    print(f"Results ({result['count']}):")
    for row in result["results"]:
        print(f"  - {row}")


def run_analyst_demo() -> None:
    print("\n" + "=" * 60)
    print("STEP 3: Cortex Analyst")
    print("=" * 60)
    question = "What was total revenue by region last quarter?"
    print(f"Semantic view: {SEMANTIC_VIEW}")
    print(f"Question:      {question}")

    response = ask_cortex_analyst(question=question, semantic_view=SEMANTIC_VIEW)
    parsed = parse_analyst_response(response)

    if parsed["text_parts"]:
        print("Explanation:", " ".join(parsed["text_parts"]))
    if parsed["sql"]:
        print("Generated SQL:", parsed["sql"])
    elif parsed["suggestions"]:
        print("Suggestions:", parsed["suggestions"])
    else:
        print("Raw response:")
        print(json.dumps(response, indent=2, default=str))


def main() -> None:
    steps = {
        "connection": run_connection_test,
        "search": run_search_demo,
        "analyst": run_analyst_demo,
        "all": None,
    }

    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step not in steps:
        print("Usage: python cortex_demo.py [connection|search|analyst|all]")
        sys.exit(1)

    if step in ("connection", "all"):
        run_connection_test()
    if step in ("search", "all"):
        run_search_demo()
    if step in ("analyst", "all"):
        run_analyst_demo()


if __name__ == "__main__":
    main()
