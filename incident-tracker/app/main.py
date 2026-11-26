"""Incident Tracker API — flagship M4.

FastAPI + PostgreSQL. Tickets survive container restarts and redeploys
because they live in Postgres, not in the app container.

Endpoints:
  GET  /health          200 only when Postgres answers; else 503
  GET  /version         {"version": <APP_VERSION>} — the git SHA of the
                        running release; the release pipeline (M5) checks
                        this matches the approved SHA.
  POST /tickets         create a ticket
  GET  /tickets         list tickets, newest first
  GET  /tickets/{id}    retrieve one ticket by ID
  PATCH /tickets/{id}   update status (and title/priority/description)

Status flow: New -> In Progress -> Resolved -> Closed.
"""

import os

import psycopg
from fastapi import FastAPI, HTTPException
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://tracker:tracker@db:5432/incidents",
)
VERSION = os.environ.get("APP_VERSION", "dev")

app = FastAPI(title="Incident Tracker")


def _conn():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def init_db() -> None:
    """Create the tickets table if it does not exist yet. Idempotent."""
    with _conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                requester TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium'
                    CHECK (priority IN ('Low', 'Medium', 'High', 'Critical')),
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'New'
                    CHECK (status IN ('New', 'In Progress', 'Resolved', 'Closed')),
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )


# The table is created lazily on first use, not at startup, so the app
# still boots (and /version still answers) while Postgres is starting
# or down. /health is the signal that reports the DB as unavailable.
_DB_READY = False


def _ensure_db() -> None:
    global _DB_READY
    if not _DB_READY:
        init_db()
        _DB_READY = True


class TicketIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    requester: str = Field(min_length=1, max_length=100)
    priority: str = "Medium"
    description: str = ""


class TicketUpdate(BaseModel):
    title: str | None = None
    priority: str | None = None
    description: str | None = None
    status: str | None = None


def _row_to_ticket(row: dict) -> dict:
    row["created_at"] = row["created_at"].isoformat()
    row["updated_at"] = row["updated_at"].isoformat()
    return row


def _db_or_503() -> None:
    try:
        _ensure_db()
    except Exception as exc:  # DB down -> not healthy; M5 rollback polls this
        raise HTTPException(status_code=503, detail=f"database unavailable: {exc}")


@app.get("/health")
def health():
    _db_or_503()
    try:
        with _conn() as conn:
            conn.execute("SELECT 1")
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"database unavailable: {exc}")
    return {"status": "healthy", "version": VERSION}


@app.get("/version")
def version():
    return {"version": VERSION}


@app.post("/tickets", status_code=201)
def create_ticket(ticket: TicketIn):
    _db_or_503()
    with _conn() as conn:
        row = conn.execute(
            """
            INSERT INTO tickets (title, requester, priority, description)
            VALUES (%s, %s, %s, %s) RETURNING *
            """,
            (ticket.title, ticket.requester, ticket.priority, ticket.description),
        ).fetchone()
        conn.commit()
    return _row_to_ticket(row)


@app.get("/tickets")
def list_tickets():
    _db_or_503()
    with _conn() as conn:
        rows = conn.execute("SELECT * FROM tickets ORDER BY id DESC").fetchall()
    return [_row_to_ticket(r) for r in rows]


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int):
    _db_or_503()
    with _conn() as conn:
        row = conn.execute(
            "SELECT * FROM tickets WHERE id = %s", (ticket_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="ticket not found")
    return _row_to_ticket(row)


@app.patch("/tickets/{ticket_id}")
def update_ticket(ticket_id: int, update: TicketUpdate):
    _db_or_503()
    changes = {k: v for k, v in update.model_dump().items() if v is not None}
    if not changes:
        raise HTTPException(status_code=400, detail="nothing to update")
    sets = ", ".join(f"{k} = %s" for k in changes)
    values = list(changes.values()) + [ticket_id]
    with _conn() as conn:
        row = conn.execute(
            f"UPDATE tickets SET {sets}, updated_at = now() "
            "WHERE id = %s RETURNING *",
            values,
        ).fetchone()
        conn.commit()
    if row is None:
        raise HTTPException(status_code=404, detail="ticket not found")
    return _row_to_ticket(row)
