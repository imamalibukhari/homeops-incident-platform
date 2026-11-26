"""M4 endpoint tests. The database is faked (no Postgres needed here);
the real DB proof is the live run on srv-docker — see README.md.
Run:  python -m pytest tests/   (from the app/ directory)
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

NOW = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
ROW = {
    "id": 1,
    "title": "VPN drops on Wi-Fi",
    "requester": "Alex Thompson",
    "priority": "High",
    "description": "VPN drops every 10 minutes",
    "status": "New",
    "created_at": NOW,
    "updated_at": NOW,
}


class FakeCursor:
    def __init__(self, fetchone=None, fetchall=None):
        self._one = fetchone
        self._all = fetchall or []

    def execute(self, *args, **kwargs):
        return self

    def fetchone(self):
        # Fresh copy each time, like a real DB row: the app mutates
        # the row in place (_row_to_ticket), so reusing one dict
        # across requests would corrupt the second read.
        return dict(self._one) if self._one is not None else None

    def fetchall(self):
        return [dict(r) for r in self._all]


class FakeConn:
    def __init__(self, fetchone=None, fetchall=None):
        self._one = fetchone
        self._all = fetchall

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, *args, **kwargs):
        return FakeCursor(self._one, self._all)

    def commit(self):
        pass


def _client(fetchone=None, fetchall=None):
    main._conn = lambda: FakeConn(fetchone, fetchall)  # noqa: SLF001
    return TestClient(main.app)


def test_version_reports_app_version():
    with _client() as client:
        assert client.get("/version").json() == {"version": main.VERSION}


def test_health_ok_when_db_answers():
    with _client() as client:
        assert client.get("/health").status_code == 200


def test_create_and_get_ticket():
    with _client(fetchone=dict(ROW)) as client:
        created = client.post(
            "/tickets",
            json={"title": "VPN drops on Wi-Fi", "requester": "Alex Thompson",
                  "priority": "High", "description": "VPN drops every 10 minutes"},
        )
        assert created.status_code == 201
        assert created.json()["id"] == 1
        got = client.get("/tickets/1")
        assert got.status_code == 200
        assert got.json()["title"] == "VPN drops on Wi-Fi"


def test_list_tickets():
    with _client(fetchall=[dict(ROW)]) as client:
        assert len(client.get("/tickets").json()) == 1


def test_get_missing_ticket_is_404():
    with _client(fetchone=None) as client:
        assert client.get("/tickets/99").status_code == 404


def test_update_status():
    updated = dict(ROW, status="In Progress")
    with _client(fetchone=updated) as client:
        resp = client.patch("/tickets/1", json={"status": "In Progress"})
        assert resp.status_code == 200
        assert resp.json()["status"] == "In Progress"


def test_update_with_nothing_is_400():
    with _client(fetchone=dict(ROW)) as client:
        assert client.patch("/tickets/1", json={}).status_code == 400
