"""Ask Cortex Analyst a question, parse the response, and optionally run the SQL."""

from __future__ import annotations

import json

from config import DATABASE, SCHEMA, SEMANTIC_VIEW
from snowflake_cortex_client import (
    ask_cortex_analyst,
    execute_sql_via_rest,
    parse_analyst_response,
)

PLACEHOLDER_MARKERS = ("YOUR_SEMANTIC_VIEW", "your_semantic_view", "<semantic_view>")


def validate_semantic_view() -> None:
    upper = SEMANTIC_VIEW.upper()
    if any(marker in upper for marker in PLACEHOLDER_MARKERS):
        raise RuntimeError(
            f"SNOWFLAKE_SEMANTIC_VIEW is still a placeholder: '{SEMANTIC_VIEW}'\n\n"
            "Fix:\n"
            "  1. In Snowflake worksheet run:\n"
            "       SHOW SEMANTIC VIEWS IN DATABASE DEV_GTUS_ASCEND_BU_DB;\n"
            "  2. Copy the fully qualified semantic view name.\n"
            "  3. Update .env:\n"
            "       SNOWFLAKE_SEMANTIC_VIEW=DEV_GTUS_ASCEND_BU_DB.<schema>.<view_name>\n\n"
            "Or run:  python list_cortex_objects.py"
        )


def main() -> None:
    validate_semantic_view()

    question = "What was total revenue by region last quarter?"

    print(f"Semantic view: {SEMANTIC_VIEW}")
    print(f"Question: {question}")

    print("\n=== Cortex Analyst (REST API) ===")
    analyst_response = ask_cortex_analyst(
        question=question,
        semantic_view=SEMANTIC_VIEW,
    )
    parsed = parse_analyst_response(analyst_response)

    if parsed["text_parts"]:
        print("Analyst explanation:")
        print("  " + " ".join(parsed["text_parts"]))

    if parsed["warnings"]:
        print("Warnings:")
        for warning in parsed["warnings"]:
            print(f"  - {warning}")

    if parsed["sql"]:
        print("\nGenerated SQL:")
        print(parsed["sql"])

        print("\n=== Executing SQL via SQL API ===")
        query_result = execute_sql_via_rest(parsed["sql"])
        print(json.dumps(query_result, indent=2, default=str))
    elif parsed["suggestions"]:
        print("\nQuestion was ambiguous. Suggested alternatives:")
        for suggestion in parsed["suggestions"]:
            print(f"  - {suggestion}")
    else:
        print("\nNo SQL or suggestions returned.")
        print(json.dumps(analyst_response, indent=2, default=str))


if __name__ == "__main__":
    main()
