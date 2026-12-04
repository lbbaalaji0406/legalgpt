"""ensure_user_exists() asks Supabase once per user per process, not on every request."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["DATABASE_URL"] = ""
import database


def test_confirmed_users_are_not_rechecked(monkeypatch):
    calls = []

    class Cur:
        rowcount = 0
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def execute(s, *a): calls.append(a[0].split()[0])
        def fetchone(s): return {"id": 7}

    class Conn:
        def cursor(s): return Cur()
        def commit(s): pass
        def close(s): pass

    monkeypatch.setattr(database, "is_postgres", lambda: True)
    monkeypatch.setattr(database, "_get_pg_conn", lambda: Conn())
    monkeypatch.setattr(database, "_PG_KNOWN_USERS", set())
    assert database.ensure_user_exists(7) == 7 and calls  # first time: real queries
    n = len(calls)
    assert database.ensure_user_exists(7) == 7 and database.ensure_user_exists(None) == 1
    assert len(calls) == n  # afterwards: no database round trips
    assert database.ensure_user_exists(8) == 8 and len(calls) > n  # a new user is still checked
