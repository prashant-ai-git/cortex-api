"""Snowflake connection configuration for Cortex API scripts."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            f"Copy .env.example to .env and set your PAT token."
        )
    return value


# --- Account / session defaults ---
# Use org-account format, e.g. MYORG-KBA76823 (NOT just kba76823).
# Find yours in Snowsight: Admin -> Accounts, or from your login URL.
ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT", "gt-gt-usa-eda-azure-us-east2-bc")
USER = os.getenv("SNOWFLAKE_USER", "PRASHANT.NARWADE@US.GT.COM")
ROLE = os.getenv("SNOWFLAKE_ROLE", "FR_NONPROD_GTUS_ASCEND_BU_DB_ENGINEER")
WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE", "NONPROD_GTUS_ASCEND_BU_WH")
DATABASE = os.getenv("SNOWFLAKE_DATABASE", "DEV_GTUS_ASCEND_BU_DB")
SCHEMA = os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC")

# Optional: set if your account needs a region/cloud suffix or custom host.
# Examples:
#   SNOWFLAKE_REGION=us-east-1.azure
#   SNOWFLAKE_HOST=myorg-kba76823.snowflakecomputing.com
REGION = os.getenv("SNOWFLAKE_REGION", "").strip()
HOST = os.getenv("SNOWFLAKE_HOST", "").strip()

ACCOUNT_URL = os.getenv(
    "SNOWFLAKE_ACCOUNT_URL",
    f"https://{HOST or ACCOUNT}.snowflakecomputing.com",
)

# --- Cortex object names (update in .env once services exist) ---
SEARCH_SERVICE = os.getenv("SNOWFLAKE_SEARCH_SERVICE", "your_cortex_search_service")
SEMANTIC_VIEW = os.getenv(
    "SNOWFLAKE_SEMANTIC_VIEW",
    f"{DATABASE}.{SCHEMA}.YOUR_SEMANTIC_VIEW",
)
MCP_SERVER_NAME = os.getenv("SNOWFLAKE_MCP_SERVER", "your_mcp_server_name")


def get_pat_token() -> str:
    return _require_env("SNOWFLAKE_PAT")


def get_connection_parameters() -> dict:
    """Parameters for snowflake.connector.connect and Snowpark Session."""
    params: dict = {
        "account": ACCOUNT,
        "user": USER,
        "token": get_pat_token(),
        "authenticator": "programmatic_access_token",
        "role": ROLE,
        "warehouse": WAREHOUSE,
        "database": DATABASE,
        "schema": SCHEMA,
    }
    if REGION:
        params["region"] = REGION
    if HOST:
        params["host"] = HOST
    return params


def get_connection_target() -> str:
    """Human-readable host the connector will try to reach."""
    if HOST:
        return HOST
    if REGION:
        return f"{ACCOUNT}.{REGION}.snowflakecomputing.com"
    return f"{ACCOUNT}.snowflakecomputing.com"
