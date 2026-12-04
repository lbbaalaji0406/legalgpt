"""The Supabase connection pool: reuse, rollback, leak recovery, stale checks (no real database)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["DATABASE_URL"] = ""
import pytest
import database
from psycopg2.extensions import TRANSACTION_STATUS_IDLE, TRANSACTION_STATUS_INTRANS
from psycopg2.pool import PoolError


class FakeConn:
    def __init__(self): self.closed, self.status, self.rollbacks, self.pings = 0, TRANSACTION_STATUS_IDLE, 0, 0
    def get_transaction_status(self): return self.status
    def rollback(self): self.rollbacks += 1; self.status = TRANSACTION_STATUS_IDLE
    def cursor(self):
        conn = self
        class Cur:
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def execute(s, q):
                conn.pings += 1
                if conn.closed: raise Exception("dead")
        return Cur()


class FakePool:
    def __init__(self, size=2): self.free, self.used, self.made, self.size, self.discarded = [], 0, 0, size, 0
    def getconn(self):
        if self.free: self.used += 1; return self.free.pop()
        if self.used >= self.size: raise PoolError("exhausted")
        self.used += 1; self.made += 1; return FakeConn()
    def putconn(self, c, close=False):
        self.used -= 1
        if close: self.discarded += 1
        else: self.free.append(c)


@pytest.fixture
def pool(monkeypatch):
    p = FakePool()
    monkeypatch.setattr(database, "_pool", lambda: p)
    monkeypatch.setattr(database.psycopg2, "connect", lambda *a, **k: "one-off")
    database._pg_idle_since.clear()
    return p


def test_close_returns_the_connection_for_reuse(pool):
    c = database._get_pg_conn(); raw = c._raw; c.close()
    assert database._get_pg_conn()._raw is raw and pool.made == 1


def test_unfinished_transaction_is_rolled_back_before_reuse(pool):
    c = database._get_pg_conn(); c._raw.status = TRANSACTION_STATUS_INTRANS; raw = c._raw; c.close()
    assert raw.rollbacks == 1 and raw in pool.free


def test_a_forgotten_close_still_frees_the_slot(pool):
    database._get_pg_conn(); database._get_pg_conn()  # dropped without close(), e.g. on an error
    assert pool.used == 0


def test_busy_pool_falls_back_to_a_one_off_connection(pool):
    held = [database._get_pg_conn(), database._get_pg_conn()]
    assert database._get_pg_conn() == "one-off"


def test_idle_connection_is_checked_and_a_dead_one_replaced(pool, monkeypatch):
    c = database._get_pg_conn(); raw = c._raw; c.close()
    database._pg_idle_since[id(raw)] -= database._PG_STALE_SECS + 1
    raw.closed = 1  # the pooler dropped it while idle
    fresh = database._get_pg_conn()
    assert fresh._raw is not raw and pool.discarded == 1
