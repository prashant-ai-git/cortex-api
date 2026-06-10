"""List Cortex Search services and Semantic Views available to your role."""

from __future__ import annotations

import json

import snowflake.connector

from config import DATABASE, SCHEMA, get_connection_parameters


def fetch_rows(sql: str) -> list[tuple]:
    with snowflake.connector.connect(**get_connection_parameters()) as conn:
        cursor = conn.cursor()
        cursor.execute(sql)
        return cursor.fetchall()


def show_cortex_search_services() -> list[dict]:
    """Search account-wide, then common schemas."""
    schemas_to_try = list(dict.fromkeys([SCHEMA, "PUBLIC", "DBO", "CORTEX"]))
    queries = ["SHOW CORTEX SEARCH SERVICES IN ACCOUNT"] + [
        f"SHOW CORTEX SEARCH SERVICES IN SCHEMA {DATABASE}.{s}" for s in schemas_to_try
    ]

    for sql in queries:
        try:
            rows = fetch_rows(sql)
            if rows:
                return [
                    {
                        "database": row[1],
                        "schema": row[2],
                        "name": row[3],
                        "full_name": f"{row[1]}.{row[2]}.{row[3]}",
                    }
                    for row in rows
                ]
        except Exception as exc:
            print(f"  (skipped: {sql} — {exc})")

    return []


def show_semantic_views() -> list[dict]:
    schemas_to_try = list(dict.fromkeys([SCHEMA, "PUBLIC", "DBO", "CORTEX"]))
    queries = [f"SHOW SEMANTIC VIEWS IN DATABASE {DATABASE}"] + [
        f"SHOW SEMANTIC VIEWS IN SCHEMA {DATABASE}.{s}" for s in schemas_to_try
    ]

    for sql in queries:
        try:
            rows = fetch_rows(sql)
            if rows:
                return [
                    {
                        "database": row[1] if len(row) > 1 else DATABASE,
                        "schema": row[2] if len(row) > 2 else SCHEMA,
                        "name": row[3] if len(row) > 3 else str(row[0]),
                        "full_name": (
                            f"{row[1]}.{row[2]}.{row[3]}"
                            if len(row) > 3
                            else f"{DATABASE}.{SCHEMA}.{row[0]}"
                        ),
                    }
                    for row in rows
                ]
        except Exception as exc:
            print(f"  (skipped: {sql} — {exc})")

    return []


def main() -> None:
    print("Discovering Cortex objects for your role...\n")

    print("=== Cortex Search Services ===")
    services = show_cortex_search_services()
    if services:
        for svc in services:
            print(f"  {svc['full_name']}")
        print("\nUpdate .env with these values:")
        first = services[0]
        print(f"  SNOWFLAKE_SEARCH_SERVICE={first['name']}")
        print(f"  SNOWFLAKE_DATABASE={first['database']}")
        print(f"  SNOWFLAKE_SCHEMA={first['schema']}")
    else:
        print("  No Cortex Search services found (or no access).")
        print("  Ask your DBA to create one, or check a different schema.")

    print("\n=== Semantic Views ===")
    views = show_semantic_views()
    if views:
        for view in views:
            print(f"  {view['full_name']}")
        print("\nUpdate .env:")
        print(f"  SNOWFLAKE_SEMANTIC_VIEW={views[0]['full_name']}")
    else:
        print(f"  No Semantic Views found in {DATABASE} (checked PUBLIC, DBO, etc.).")
        print("  Cortex Analyst needs a Semantic View or semantic model YAML on a stage.")
        print("  Ask your DBA, or create one in Snowsight: Data -> Semantic Views.")

    print("\n=== Current .env placeholders ===")
    print(json.dumps(
        {
            "SNOWFLAKE_SEARCH_SERVICE": "your_cortex_search_service  <-- replace this",
            "SNOWFLAKE_SEMANTIC_VIEW": "DEV_GTUS_ASCEND_BU_DB.DBO.YOUR_SEMANTIC_VIEW  <-- replace this",
        },
        indent=2,
    ))


if __name__ == "__main__":
    main()
