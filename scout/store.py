"""Saves research jobs and their reports in a small SQLite database file."""
import json
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

from . import config


def _connect():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS jobs (
               id TEXT PRIMARY KEY,
               question TEXT NOT NULL,
               status TEXT NOT NULL,
               progress TEXT NOT NULL DEFAULT '[]',
               report TEXT,
               error TEXT,
               created_at TEXT NOT NULL,
               visitor_id TEXT,
               ip_hash TEXT
           )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS signups (
               email_key TEXT PRIMARY KEY,
               first_name TEXT NOT NULL,
               surname TEXT NOT NULL,
               email TEXT NOT NULL,
               email_ok INTEGER NOT NULL DEFAULT 0,
               created_at TEXT NOT NULL,
               updated_at TEXT NOT NULL,
               token TEXT NOT NULL UNIQUE,
               token_created_at TEXT NOT NULL,
               downloads INTEGER NOT NULL DEFAULT 0
           )"""
    )
    conn.execute("CREATE TABLE IF NOT EXISTS spend (month TEXT PRIMARY KEY, usd REAL NOT NULL DEFAULT 0)")
    # Saved runs of the demo's preset questions, which visitors can replay for free.
    conn.execute("CREATE TABLE IF NOT EXISTS recordings (name TEXT PRIMARY KEY, data TEXT NOT NULL, made_at TEXT NOT NULL)")
    # What the background researcher found for each team in the Agent Library: a draft for the owner
    # to check, and the version they published (see sourcing.py).
    conn.execute(
        """CREATE TABLE IF NOT EXISTS fresh_notes (
               team TEXT PRIMARY KEY,
               tried_at TEXT,
               draft TEXT,
               draft_at TEXT,
               published TEXT,
               published_at TEXT
           )"""
    )
    # Databases made before the live demo existed lack the last two columns. Add them.
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(jobs)")}
    for column in ("visitor_id", "ip_hash"):
        if column not in columns:
            try:
                conn.execute(f"ALTER TABLE jobs ADD COLUMN {column} TEXT")
            except sqlite3.OperationalError:
                pass  # another request added it a moment ago
    return conn


def utcnow() -> datetime:
    """The current time in UTC. Tests replace this to pretend it is another day."""
    return datetime.now(timezone.utc)


def today() -> str:
    """Today's date in UTC, like 2026-11-11. Daily limits reset when this changes."""
    return utcnow().date().isoformat()


def _now() -> str:
    return utcnow().isoformat(timespec="seconds")


def create_job(question: str) -> str:
    job_id = uuid.uuid4().hex[:12]
    with _connect() as conn:
        conn.execute(
            "INSERT INTO jobs (id, question, status, created_at) VALUES (?, ?, 'running', ?)",
            (job_id, question, _now()),
        )
    return job_id


def try_create_job(
    question: str,
    daily_limit: int,
    *,
    visitor_id: str | None = None,
    ip_hash: str | None = None,
    per_visitor_limit: int | None = None,
    can_start: bool = True,
) -> tuple[str | None, str | None]:
    """Check the limits and record the question in one step.

    Doing both inside one locked transaction means two people pressing Ask at
    the same moment can't both slip under a limit. Returns (job_id, None) when
    the question is accepted, or (None, reason) when it isn't. The reason is
    "daily" (everyone's limit for today), "visitor" (this visitor's limit) or
    "busy" (the limits are fine but Scout is already working on a question).
    A refused question is not recorded, so it doesn't count against anyone.
    """
    conn = _connect()
    conn.isolation_level = None  # we start and finish the transaction ourselves
    try:
        conn.execute("BEGIN IMMEDIATE")  # lock the database for writing until COMMIT
        try:
            day = today()
            used_today = conn.execute("SELECT COUNT(*) FROM jobs WHERE created_at >= ?", (day,)).fetchone()[0]
            if used_today >= daily_limit:
                reason = "daily"
            elif per_visitor_limit is not None and conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE ip_hash = ? AND created_at >= ?", (ip_hash, day)
            ).fetchone()[0] >= per_visitor_limit:
                reason = "visitor"
            elif not can_start:
                reason = "busy"
            else:
                reason = None
                job_id = uuid.uuid4().hex[:12]
                conn.execute(
                    "INSERT INTO jobs (id, question, status, created_at, visitor_id, ip_hash) "
                    "VALUES (?, ?, 'running', ?, ?, ?)",
                    (job_id, question, _now(), visitor_id, ip_hash),
                )
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()
    return (None, reason) if reason else (job_id, None)


def add_progress(job_id: str, message: str) -> None:
    with _connect() as conn:
        row = conn.execute("SELECT progress FROM jobs WHERE id = ?", (job_id,)).fetchone()
        progress = json.loads(row["progress"]) + [message]
        conn.execute("UPDATE jobs SET progress = ? WHERE id = ?", (json.dumps(progress), job_id))


def finish_job(job_id: str, report: str) -> None:
    with _connect() as conn:
        conn.execute("UPDATE jobs SET status = 'done', report = ? WHERE id = ?", (report, job_id))


def fail_job(job_id: str, error: str) -> None:
    with _connect() as conn:
        conn.execute("UPDATE jobs SET status = 'failed', error = ? WHERE id = ?", (error, job_id))


def get_job(job_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if row is None:
        return None
    job = dict(row)
    job["progress"] = json.loads(job["progress"])
    return job


def list_jobs(limit: int = 20, visitor_id: str | None = None) -> list[dict]:
    """The most recent questions: everyone's, or only one visitor's if visitor_id is given."""
    query = "SELECT id, question, status, created_at FROM jobs"
    params: tuple = ()
    if visitor_id is not None:
        query += " WHERE visitor_id = ?"
        params = (visitor_id,)
    with _connect() as conn:
        rows = conn.execute(query + " ORDER BY created_at DESC LIMIT ?", params + (limit,)).fetchall()
    return [dict(r) for r in rows]


def count_jobs_today() -> int:
    with _connect() as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM jobs WHERE created_at >= ?", (today(),)).fetchone()
    return row["n"]


def delete_old_jobs(days: int) -> int:
    """Delete questions and reports older than this many days. Returns how many were deleted."""
    cutoff = (utcnow() - timedelta(days=days)).isoformat(timespec="seconds")
    with _connect() as conn:
        deleted = conn.execute("DELETE FROM jobs WHERE created_at < ?", (cutoff,)).rowcount
    return deleted


def forget_old_fingerprints() -> None:
    """Wipe visitor fingerprints from earlier days. Only today's are needed, to count today's questions."""
    with _connect() as conn:
        conn.execute("UPDATE jobs SET ip_hash = NULL WHERE ip_hash IS NOT NULL AND created_at < ?", (today(),))


def fail_unfinished_jobs(message: str) -> None:
    """Mark questions that were still running when Scout stopped, so their pages stop waiting."""
    with _connect() as conn:
        conn.execute("UPDATE jobs SET status = 'failed', error = ? WHERE status = 'running'", (message,))


# ------------------------------------------------------------- the free book
def save_signup(first_name: str, surname: str, email: str, email_ok: bool) -> str:
    """Record a reader who asked for the book, and return a fresh download token.

    Asking again with the same email updates their details (including whether
    they're happy to get emails) rather than adding a second entry.
    """
    token = secrets.token_urlsafe(24)
    now = _now()
    with _connect() as conn:
        conn.execute(
            """INSERT INTO signups (email_key, first_name, surname, email, email_ok, created_at,
                                    updated_at, token, token_created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(email_key) DO UPDATE SET
                   first_name = excluded.first_name, surname = excluded.surname, email = excluded.email,
                   email_ok = excluded.email_ok, updated_at = excluded.updated_at,
                   token = excluded.token, token_created_at = excluded.token_created_at""",
            (email.lower(), first_name, surname, email, int(email_ok), now, now, token, now),
        )
    return token


def find_signup(token: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM signups WHERE token = ?", (token,)).fetchone()
    return dict(row) if row else None


def count_download(token: str) -> None:
    with _connect() as conn:
        conn.execute("UPDATE signups SET downloads = downloads + 1 WHERE token = ?", (token,))


def list_signups() -> list[dict]:
    """Every reader, oldest first."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT email_key, first_name, surname, email, email_ok, created_at, updated_at, downloads "
            "FROM signups ORDER BY created_at"
        ).fetchall()
    return [dict(r) for r in rows]


def delete_signup(email_key: str) -> bool:
    """Forget a reader completely, for example when they ask to have their details deleted.
    Their download links stop working too. Returns whether there was anyone to delete."""
    with _connect() as conn:
        return conn.execute("DELETE FROM signups WHERE email_key = ?", (email_key,)).rowcount > 0


# ------------------------------------------------------- what the demo spends
def this_month() -> str:
    """The current month in UTC, like 2026-11. The demo's budget resets when this changes."""
    return utcnow().strftime("%Y-%m")


def add_spend(usd: float) -> None:
    if usd <= 0:
        return
    with _connect() as conn:
        conn.execute(
            "INSERT INTO spend (month, usd) VALUES (?, ?) ON CONFLICT(month) DO UPDATE SET usd = usd + excluded.usd",
            (this_month(), usd),
        )


def spend_this_month() -> float:
    with _connect() as conn:
        row = conn.execute("SELECT usd FROM spend WHERE month = ?", (this_month(),)).fetchone()
    return float(row["usd"]) if row else 0.0


# ------------------------------------------------------------ saved runs
def save_recording(name: str, data: dict) -> None:
    """Keep a finished run of a preset question, replacing any earlier one."""
    with _connect() as conn:
        conn.execute(
            "INSERT INTO recordings (name, data, made_at) VALUES (?, ?, ?) "
            "ON CONFLICT(name) DO UPDATE SET data = excluded.data, made_at = excluded.made_at",
            (name, json.dumps(data, ensure_ascii=False), _now()),
        )


def get_recording(name: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT data FROM recordings WHERE name = ?", (name,)).fetchone()
    return json.loads(row["data"]) if row else None


def recording_dates() -> dict[str, str]:
    """When each saved run was made, by name."""
    with _connect() as conn:
        return {row["name"]: row["made_at"] for row in conn.execute("SELECT name, made_at FROM recordings")}


# ------------------------------------------------- fresh notes for the Agent Library
def note_research_try(team: str) -> None:
    """Remember when a team was last researched, found or not, so a failure isn't retried (and paid for) at once."""
    with _connect() as conn:
        conn.execute("INSERT INTO fresh_notes (team, tried_at) VALUES (?, ?) "
                     "ON CONFLICT(team) DO UPDATE SET tried_at = excluded.tried_at", (team, _now()))


def save_draft_notes(team: str, facts: list[dict]) -> None:
    """Keep what the researcher found, for the owner to check. The published notes don't change."""
    with _connect() as conn:
        conn.execute("INSERT INTO fresh_notes (team, draft, draft_at) VALUES (?, ?, ?) "
                     "ON CONFLICT(team) DO UPDATE SET draft = excluded.draft, draft_at = excluded.draft_at",
                     (team, json.dumps(facts, ensure_ascii=False), utcnow().isoformat(timespec="microseconds")))


def fresh_notes() -> dict[str, dict]:
    """Every team's notes, by team, with `draft` and `published` as lists of facts (or None)."""
    with _connect() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM fresh_notes")]
    for row in rows:
        for key in ("draft", "published"):
            row[key] = json.loads(row[key]) if row[key] else None
    return {row["team"]: row for row in rows}


def publish_notes(team: str, draft_at: str, facts: list[dict]) -> bool:
    """Put the checked facts on the website and clear the draft. False if the draft has been
    replaced since the owner looked at it, so nobody publishes something they haven't read."""
    with _connect() as conn:
        return conn.execute(
            "UPDATE fresh_notes SET published = ?, published_at = draft_at, draft = NULL, draft_at = NULL "
            "WHERE team = ? AND draft_at = ?", (json.dumps(facts, ensure_ascii=False), team, draft_at)).rowcount > 0


def discard_draft_notes(team: str, draft_at: str) -> bool:
    with _connect() as conn:
        return conn.execute("UPDATE fresh_notes SET draft = NULL, draft_at = NULL WHERE team = ? AND draft_at = ?",
                            (team, draft_at)).rowcount > 0


def unpublish_notes(team: str) -> None:
    with _connect() as conn:
        conn.execute("UPDATE fresh_notes SET published = NULL, published_at = NULL WHERE team = ?", (team,))
