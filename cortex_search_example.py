"""Query a Cortex Search Service via REST API and Snowflake Python API.

Usage:
  # Simple query
  python cortex_search_example.py --query "refund policies for enterprise customers"

  # Full request from JSON (filters, columns, etc.)
  python cortex_search_example.py --request search_requests/refund_policy.json

  # REST only
  python cortex_search_example.py --api rest --query "hospitality experts" --limit 5
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from snowflake.core import Root
from snowflake.snowpark import Session

from config import DATABASE, SCHEMA, SEARCH_SERVICE, get_connection_parameters
from snowflake_cortex_client import query_cortex_search_rest

PLACEHOLDER_NAMES = {
    "your_cortex_search_service",
    "your_search_service",
    "<your_service_name>",
}

ApiMode = Literal["rest", "python", "both"]


@dataclass
class SearchRequest:
    query: str
    columns: list[str] | None = None
    filter: dict[str, Any] | None = None
    limit: int = 10
    experimental: dict[str, Any] | None = None
    scoring_config: dict[str, Any] | None = None
    scoring_profile: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SearchRequest:
        query = data.get("query")
        if not query or not isinstance(query, str):
            raise ValueError('Request must include a non-empty "query" string.')

        limit = data.get("limit", 10)
        if not isinstance(limit, int) or limit < 1:
            raise ValueError('"limit" must be a positive integer.')

        columns = data.get("columns")
        if columns is not None and not isinstance(columns, list):
            raise ValueError('"columns" must be a list of strings.')

        filter_obj = data.get("filter")
        if filter_obj is not None and not isinstance(filter_obj, dict):
            raise ValueError('"filter" must be a JSON object.')

        experimental = data.get("experimental")
        if experimental is not None and not isinstance(experimental, dict):
            raise ValueError('"experimental" must be a JSON object.')

        scoring_config = data.get("scoring_config")
        if scoring_config is not None and not isinstance(scoring_config, dict):
            raise ValueError('"scoring_config" must be a JSON object.')

        scoring_profile = data.get("scoring_profile")
        if scoring_profile is not None and not isinstance(scoring_profile, str):
            raise ValueError('"scoring_profile" must be a string.')

        return cls(
            query=query,
            columns=columns,
            filter=filter_obj,
            limit=limit,
            experimental=experimental,
            scoring_config=scoring_config,
            scoring_profile=scoring_profile,
        )

    @classmethod
    def from_json_file(cls, path: Path) -> SearchRequest:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"Request file must contain a JSON object: {path}")
        return cls.from_dict(data)

    @classmethod
    def from_args(cls, args: argparse.Namespace) -> SearchRequest:
        if args.request:
            return cls.from_json_file(Path(args.request))

        if not args.query:
            raise ValueError("Provide --query or --request <file.json>.")

        columns = [c.strip() for c in args.columns.split(",") if c.strip()] if args.columns else None

        filter_obj = None
        if args.filter:
            filter_obj = json.loads(args.filter)
            if not isinstance(filter_obj, dict):
                raise ValueError("--filter must be a JSON object.")
        elif args.filter_file:
            filter_obj = json.loads(Path(args.filter_file).read_text(encoding="utf-8"))
            if not isinstance(filter_obj, dict):
                raise ValueError("--filter-file must contain a JSON object.")

        experimental = None
        if args.experimental:
            experimental = json.loads(args.experimental)
            if not isinstance(experimental, dict):
                raise ValueError("--experimental must be a JSON object.")

        return cls(
            query=args.query,
            columns=columns,
            filter=filter_obj,
            limit=args.limit,
            experimental=experimental,
        )


def validate_search_service() -> None:
    if SEARCH_SERVICE.lower() in PLACEHOLDER_NAMES or SEARCH_SERVICE.startswith("your_"):
        raise RuntimeError(
            f"SNOWFLAKE_SEARCH_SERVICE is still a placeholder: '{SEARCH_SERVICE}'\n\n"
            "Fix:\n"
            "  1. In Snowflake worksheet run:\n"
            "       SHOW CORTEX SEARCH SERVICES IN ACCOUNT;\n"
            "  2. Copy the real service NAME from the output.\n"
            "  3. Update .env:\n"
            "       SNOWFLAKE_SEARCH_SERVICE=<real_name>\n"
            "       SNOWFLAKE_SCHEMA=<schema_where_service_lives>\n\n"
            "Or run:  python list_cortex_objects.py"
        )


def search_via_rest(request: SearchRequest) -> None:
    print("\n=== Cortex Search (REST API) ===")
    result = query_cortex_search_rest(
        database=DATABASE,
        schema=SCHEMA,
        service_name=SEARCH_SERVICE,
        query=request.query,
        columns=request.columns,
        filter_obj=request.filter,
        limit=request.limit,
        scoring_config=request.scoring_config,
        scoring_profile=request.scoring_profile,
        experimental=request.experimental,
    )
    print(f"request_id: {result['request_id']}")
    if result.get("query_id"):
        print(f"query_id: {result['query_id']}")
    print(f"result count: {result['count']}")
    for row in result["results"]:
        print(f"  - {row}")


def search_via_python_api(request: SearchRequest) -> None:
    print("\n=== Cortex Search (Snowflake Python API) ===")
    session = Session.builder.configs(get_connection_parameters()).create()
    root = Root(session)

    service = (
        root.databases[DATABASE]
        .schemas[SCHEMA]
        .cortex_search_services[SEARCH_SERVICE]
    )

    search_kwargs: dict[str, Any] = {"query": request.query, "limit": request.limit}
    if request.columns:
        search_kwargs["columns"] = request.columns
    if request.filter:
        search_kwargs["filter"] = request.filter
    if request.scoring_config:
        search_kwargs["scoring_config"] = request.scoring_config
    if request.scoring_profile:
        search_kwargs["scoring_profile"] = request.scoring_profile

    response = service.search(**search_kwargs)
    print(response.to_json())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run Cortex Search queries without editing source code.",
    )
    parser.add_argument(
        "--request",
        help="Path to a JSON file with query, columns, filter, limit, etc.",
    )
    parser.add_argument("--query", "-q", help="Natural-language search query.")
    parser.add_argument(
        "--columns",
        help="Comma-separated columns to return, e.g. doc_id,content,category",
    )
    parser.add_argument(
        "--filter",
        help='Filter JSON object, e.g. \'{"@eq": {"category": "policy"}}\'',
    )
    parser.add_argument(
        "--filter-file",
        help="Path to a JSON file containing only the filter object.",
    )
    parser.add_argument("--limit", type=int, default=10, help="Max results (default: 10).")
    parser.add_argument(
        "--experimental",
        help='Experimental options JSON, e.g. \'{"returnQueryId": true}\'',
    )
    parser.add_argument(
        "--api",
        choices=["rest", "python", "both"],
        default="both",
        help="Which API surface to call (default: both).",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.request and not args.query:
        parser.print_help()
        sys.exit(1)

    validate_search_service()
    request = SearchRequest.from_args(args)

    print(f"Search service: {DATABASE}.{SCHEMA}.{SEARCH_SERVICE}")
    print(f"Query: {request.query}")
    if request.columns:
        print(f"Columns: {request.columns}")
    if request.filter:
        print(f"Filter: {request.filter}")
    print(f"Limit: {request.limit}")

    if args.api in ("rest", "both"):
        search_via_rest(request)
    if args.api in ("python", "both"):
        search_via_python_api(request)


if __name__ == "__main__":
    main()
