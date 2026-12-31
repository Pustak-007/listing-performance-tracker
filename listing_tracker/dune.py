"""Minimal Dune API client for the SQL files in sql/.

Uses POST /api/v1/sql/execute, then the execution status and results endpoints.
NOTE: tested only with a mocked session; not run against the live API.
"""
from __future__ import annotations

import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

API = "https://api.dune.com/api/v1"
SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
QUERIES = ("volume_retention", "unique_traders", "taker_flow")


class DuneError(Exception):
    pass


def render_sql(name: str, blockchain: str, address: str, launch_ms: int) -> str:
    """Fill {{parameters}}. Values are validated because this is string substitution."""
    if not re.fullmatch(r"[a-z0-9_]+", blockchain):
        raise ValueError("invalid blockchain name")
    if not re.fullmatch(r"0x[0-9a-fA-F]{40}", address):
        raise ValueError("only EVM token addresses are supported")
    launch = datetime.fromtimestamp(launch_ms / 1000, tz=timezone.utc)
    sql = (SQL_DIR / f"{name}.sql").read_text()
    for key, value in {"blockchain": blockchain, "token_address": address.lower(),
                       "launch_date": launch.strftime("%Y-%m-%d"),
                       "launch_time": launch.strftime("%Y-%m-%d %H:%M:%S")}.items():
        sql = sql.replace("{{" + key + "}}", value)
    return sql


class DuneClient:
    def __init__(self, api_key: str | None = None, session=None, sleep=time.sleep,
                 poll_seconds: float = 3, max_polls: int = 200):
        key = api_key or os.environ.get("DUNE_API_KEY")
        if not key:
            raise DuneError("DUNE_API_KEY is not set")
        self.headers = {"X-Dune-Api-Key": key}
        self.session = session or requests.Session()
        self.sleep, self.poll_seconds, self.max_polls = sleep, poll_seconds, max_polls

    def _call(self, method: str, path: str, **kwargs) -> dict:
        response = self.session.request(method, f"{API}{path}", headers=self.headers, timeout=60, **kwargs)
        if response.status_code != 200:
            raise DuneError(f"Dune HTTP {response.status_code} on {path}")
        return response.json()

    def run_sql(self, sql: str) -> list[dict]:
        execution = self._call("POST", "/sql/execute", json={"sql": sql})["execution_id"]
        for _ in range(self.max_polls):
            status = self._call("GET", f"/execution/{execution}/status")
            state = status.get("state")
            if state == "QUERY_STATE_COMPLETED":
                return self._call("GET", f"/execution/{execution}/results")["result"]["rows"]
            if state in ("QUERY_STATE_FAILED", "QUERY_STATE_CANCELED", "QUERY_STATE_EXPIRED",
                         "QUERY_STATE_COMPLETED_PARTIAL"):
                detail = (status.get("error") or {}).get("message", "")
                raise DuneError(f"{state} {detail}".strip())
            self.sleep(self.poll_seconds)
        raise DuneError("timed out waiting for the query")
