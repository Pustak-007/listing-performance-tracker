"""Dune paths are tested with a fake session and a local DuckDB copy of the logic.

Nothing here talks to Dune, so it does not prove the SQL runs on DuneSQL.
"""
import duckdb
import pytest
import sqlglot

from listing_tracker import dune

ADDRESS = "0x" + "ab" * 20
LAUNCH_MS = 1679576640000  # 2023-03-23 13:04 UTC


class Response:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def json(self):
        return self.payload


class Session:
    def __init__(self, *payloads):
        self.payloads, self.calls = list(payloads), []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url.split("/v1")[1]))
        return Response(self.payloads.pop(0))


def test_execute_poll_fetch():
    session = Session({"execution_id": "E"}, {"state": "QUERY_STATE_EXECUTING"},
                      {"state": "QUERY_STATE_COMPLETED"}, {"result": {"rows": [{"day_n": 1}]}})
    client = dune.DuneClient("test-key", session=session, sleep=lambda s: None)
    assert client.run_sql("SELECT 1") == [{"day_n": 1}]
    assert session.calls[0] == ("POST", "/sql/execute") and session.calls[-1] == ("GET", "/execution/E/results")


def test_failed_query_raises():
    session = Session({"execution_id": "E"}, {"state": "QUERY_STATE_FAILED", "error": {"message": "boom"}})
    with pytest.raises(dune.DuneError, match="boom"):
        dune.DuneClient("test-key", session=session).run_sql("SELECT 1")


def test_missing_key(monkeypatch):
    monkeypatch.delenv("DUNE_API_KEY", raising=False)
    with pytest.raises(dune.DuneError):
        dune.DuneClient()


def test_rejects_unsafe_parameters():
    with pytest.raises(ValueError):
        dune.render_sql("taker_flow", "arbitrum'; --", ADDRESS, LAUNCH_MS)
    with pytest.raises(ValueError):
        dune.render_sql("taker_flow", "arbitrum", "not-an-address", LAUNCH_MS)


@pytest.mark.parametrize("name", dune.QUERIES)
def test_sql_parses_and_computes_on_synthetic_rows(name):
    sql = dune.render_sql(name, "arbitrum", ADDRESS, LAUNCH_MS)
    assert "{{" not in sql
    sqlglot.parse_one(sql, read="trino")
    local = sql.replace(ADDRESS, "'T'").replace("dex.trades", "trades")
    local = sqlglot.transpile(local, read="trino", write="duckdb")[0]
    db = duckdb.connect()
    db.execute("CREATE TABLE trades (blockchain VARCHAR, block_month DATE, block_time TIMESTAMP, "
               "amount_usd DOUBLE, token_bought_address VARCHAR, token_sold_address VARCHAR, tx_from VARCHAR)")
    db.execute("""INSERT INTO trades VALUES
        ('arbitrum','2023-03-01','2023-03-23 14:00:00',100,'T','U','w1'),
        ('arbitrum','2023-03-01','2023-03-23 15:00:00',40,'U','T','w1'),
        ('arbitrum','2023-03-01','2023-03-29 14:00:00',10,'T','U','w2'),
        ('arbitrum','2023-03-01','2023-03-23 12:00:00',999,'T','U','before-launch'),
        ('ethereum','2023-03-01','2023-03-23 14:00:00',999,'T','U','other-chain')""")
    rows = db.execute(local).fetchall()
    expected = {"volume_retention": [(1, 140, 2), (7, 10, 1)],
                "unique_traders": [(1, 1), (7, 1)],
                "taker_flow": [(1, 100, 40), (7, 10, 0)]}
    assert rows == expected[name]
