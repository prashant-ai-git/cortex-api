"""Verify Snowflake connectivity using your PAT and connection parameters."""

from __future__ import annotations

import snowflake.connector

from config import get_connection_parameters


def main() -> None:
    params = get_connection_parameters()
    print("Connecting to Snowflake...")
    print(f"  account:   {params['account']}")
    print(f"  user:      {params['user']}")
    print(f"  role:      {params['role']}")
    print(f"  warehouse: {params['warehouse']}")
    print(f"  database:  {params['database']}")
    print(f"  schema:    {params['schema']}")

    with snowflake.connector.connect(**params) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE(), "
            "CURRENT_DATABASE(), CURRENT_SCHEMA()"
        )
        user, role, warehouse, database, schema = cursor.fetchone()
        print("\nConnection successful.")
        print(f"  CURRENT_USER():      {user}")
        print(f"  CURRENT_ROLE():      {role}")
        print(f"  CURRENT_WAREHOUSE(): {warehouse}")
        print(f"  CURRENT_DATABASE():  {database}")
        print(f"  CURRENT_SCHEMA():    {schema}")


if __name__ == "__main__":
    main()
