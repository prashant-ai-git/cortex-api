"""Snowflake connection test API — returns ok when connected, no Cortex calls."""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import snowflake.connector

from config import (
    ACCOUNT,
    DATABASE,
    ROLE,
    SCHEMA,
    USER,
    WAREHOUSE,
    get_connection_parameters,
    get_connection_target,
)


def test_db_connection() -> dict[str, Any]:
    """
    Test Snowflake connectivity only.

    Returns:
        {"status": "ok", ...} on success
        {"status": "error", "message": "..."} on failure
    """
    try:
        params = get_connection_parameters()
        with snowflake.connector.connect(**params) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()

        return {
            "status": "ok",
            "message": "Connected to Snowflake",
            "host": get_connection_target(),
            "account": ACCOUNT,
            "user": USER,
            "role": ROLE,
            "warehouse": WAREHOUSE,
            "database": DATABASE,
            "schema": SCHEMA,
        }
    except Exception as exc:
        message = str(exc)
        if "404" in message:
            hint = (
                "Snowflake account not found. Set SNOWFLAKE_ACCOUNT and "
                "SNOWFLAKE_HOST in .env to match your login URL."
            )
        elif "PAT" in message.upper() or "programmatic access token" in message.lower():
            hint = (
                "Your PAT is invalid or expired. Create a new token in Snowflake "
                "and update SNOWFLAKE_PAT in .env."
            )
        else:
            hint = "Check SNOWFLAKE_PAT, role, and warehouse in .env."

        return {
            "status": "error",
            "message": message,
            "host": get_connection_target(),
            "hint": hint,
        }


class TestDbConnectionHandler(BaseHTTPRequestHandler):
    """HTTP handler for GET /testdbconnection."""

    def do_GET(self) -> None:
        if self.path.rstrip("/") != "/testdbconnection":
            self._send_json(404, {"status": "error", "message": "Not found"})
            return

        result = test_db_connection()
        http_status = 200 if result["status"] == "ok" else 503
        self._send_json(http_status, result)

    def _send_json(self, http_status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(http_status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        return


def serve(host: str = "127.0.0.1", port: int = 8080) -> None:
    server = HTTPServer((host, port), TestDbConnectionHandler)
    print(f"testdbconnection API running at http://{host}:{port}/testdbconnection")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--serve":
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8080
        serve(port=port)
        return

    result = test_db_connection()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
