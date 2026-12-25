"""Database connection, schema initialization, and SQLite/PostgreSQL adapter.

- Uses **Managed PostgreSQL** (`psycopg`) when `DATABASE_URL` is configured
  (recommended for Google Cloud Run / production persistent storage).
- Automatically falls back to **SQLite** (`instance/futurepath.db`) for local
  development and automated tests when `DATABASE_URL` is unset.

All 10 table names and existing route queries remain unchanged.
"""

import re
import sqlite3
from pathlib import Path
from flask import current_app, g


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS Skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    category TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    is_sample INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS Career_Goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE COLLATE NOCASE,
    title TEXT NOT NULL,
    subtitle TEXT NOT NULL DEFAULT '',
    recommendation TEXT NOT NULL DEFAULT '',
    core_skills_json TEXT NOT NULL DEFAULT '[]',
    portfolio_score INTEGER NOT NULL DEFAULT 65,
    is_sample INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS Student_Profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    branch TEXT NOT NULL,
    academic_year TEXT NOT NULL,
    cgpa REAL,
    technical_skills TEXT NOT NULL DEFAULT '[]',
    skill_proficiency TEXT NOT NULL DEFAULT '{}',
    career_interests TEXT NOT NULL DEFAULT '[]',
    career_goal_id INTEGER,
    career_goals_text TEXT NOT NULL DEFAULT '',
    preferred_language TEXT NOT NULL DEFAULT 'English',
    learning_preferences TEXT NOT NULL DEFAULT '[]',
    bio TEXT NOT NULL DEFAULT '',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES Users (id) ON DELETE CASCADE,
    FOREIGN KEY (career_goal_id) REFERENCES Career_Goals (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    organization TEXT NOT NULL,
    category TEXT NOT NULL,
    location TEXT NOT NULL,
    deadline TEXT NOT NULL,
    deadline_label TEXT NOT NULL,
    stipend_or_reward TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    summary TEXT NOT NULL,
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS Opportunity_Requirements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    opportunity_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    required_level TEXT NOT NULL DEFAULT 'Intermediate',
    is_mandatory INTEGER NOT NULL DEFAULT 1,
    UNIQUE (opportunity_id, skill_id),
    FOREIGN KEY (opportunity_id) REFERENCES Opportunities (id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES Skills (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Learning_Tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_code TEXT NOT NULL UNIQUE,
    career_goal_id INTEGER NOT NULL,
    phase TEXT NOT NULL,
    duration_label TEXT NOT NULL,
    title TEXT NOT NULL,
    skill_name TEXT NOT NULL,
    estimated_hours TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_sample INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (career_goal_id) REFERENCES Career_Goals (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Student_Progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    task_id INTEGER NOT NULL,
    is_completed INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, task_id),
    FOREIGN KEY (user_id) REFERENCES Users (id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES Learning_Tasks (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Uploaded_Notices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    title TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    filename TEXT NOT NULL DEFAULT '',
    page_count INTEGER NOT NULL DEFAULT 1,
    pages_json TEXT NOT NULL DEFAULT '[]',
    category TEXT NOT NULL DEFAULT 'Campus Notice',
    priority TEXT NOT NULL DEFAULT 'Standard',
    deadline TEXT NOT NULL DEFAULT '',
    department TEXT NOT NULL DEFAULT '',
    eligibility TEXT NOT NULL DEFAULT '',
    action_items_json TEXT NOT NULL DEFAULT '[]',
    required_documents_json TEXT NOT NULL DEFAULT '[]',
    instructions_json TEXT NOT NULL DEFAULT '[]',
    verified INTEGER NOT NULL DEFAULT 1,
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES Users (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Activity_Logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action_type TEXT NOT NULL,
    description TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES Users (id) ON DELETE CASCADE
);
"""


POSTGRES_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS Users (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')),
    updated_at TEXT NOT NULL DEFAULT (TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS'))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower ON Users (LOWER(email));

CREATE TABLE IF NOT EXISTS Skills (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    is_sample INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_skills_name_lower ON Skills (LOWER(name));

CREATE TABLE IF NOT EXISTS Career_Goals (
    id SERIAL PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    subtitle TEXT NOT NULL DEFAULT '',
    recommendation TEXT NOT NULL DEFAULT '',
    core_skills_json TEXT NOT NULL DEFAULT '[]',
    portfolio_score INTEGER NOT NULL DEFAULT 65,
    is_sample INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_career_goals_slug_lower ON Career_Goals (LOWER(slug));

CREATE TABLE IF NOT EXISTS Student_Profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES Users (id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    branch TEXT NOT NULL,
    academic_year TEXT NOT NULL,
    cgpa DOUBLE PRECISION,
    technical_skills TEXT NOT NULL DEFAULT '[]',
    skill_proficiency TEXT NOT NULL DEFAULT '{}',
    career_interests TEXT NOT NULL DEFAULT '[]',
    career_goal_id INTEGER REFERENCES Career_Goals (id) ON DELETE SET NULL,
    career_goals_text TEXT NOT NULL DEFAULT '',
    preferred_language TEXT NOT NULL DEFAULT 'English',
    learning_preferences TEXT NOT NULL DEFAULT '[]',
    bio TEXT NOT NULL DEFAULT '',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')),
    updated_at TEXT NOT NULL DEFAULT (TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS'))
);

CREATE TABLE IF NOT EXISTS Opportunities (
    id SERIAL PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    organization TEXT NOT NULL,
    category TEXT NOT NULL,
    location TEXT NOT NULL,
    deadline TEXT NOT NULL,
    deadline_label TEXT NOT NULL,
    stipend_or_reward TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    summary TEXT NOT NULL,
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS'))
);

CREATE TABLE IF NOT EXISTS Opportunity_Requirements (
    id SERIAL PRIMARY KEY,
    opportunity_id INTEGER NOT NULL REFERENCES Opportunities (id) ON DELETE CASCADE,
    skill_id INTEGER NOT NULL REFERENCES Skills (id) ON DELETE CASCADE,
    required_level TEXT NOT NULL DEFAULT 'Intermediate',
    is_mandatory INTEGER NOT NULL DEFAULT 1,
    UNIQUE (opportunity_id, skill_id)
);

CREATE TABLE IF NOT EXISTS Learning_Tasks (
    id SERIAL PRIMARY KEY,
    task_code TEXT NOT NULL UNIQUE,
    career_goal_id INTEGER NOT NULL REFERENCES Career_Goals (id) ON DELETE CASCADE,
    phase TEXT NOT NULL,
    duration_label TEXT NOT NULL,
    title TEXT NOT NULL,
    skill_name TEXT NOT NULL,
    estimated_hours TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_sample INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS Student_Progress (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES Users (id) ON DELETE CASCADE,
    task_id INTEGER NOT NULL REFERENCES Learning_Tasks (id) ON DELETE CASCADE,
    is_completed INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT (TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')),
    UNIQUE (user_id, task_id)
);

CREATE TABLE IF NOT EXISTS Uploaded_Notices (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES Users (id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    filename TEXT NOT NULL DEFAULT '',
    page_count INTEGER NOT NULL DEFAULT 1,
    pages_json TEXT NOT NULL DEFAULT '[]',
    category TEXT NOT NULL DEFAULT 'Campus Notice',
    priority TEXT NOT NULL DEFAULT 'Standard',
    deadline TEXT NOT NULL DEFAULT '',
    department TEXT NOT NULL DEFAULT '',
    eligibility TEXT NOT NULL DEFAULT '',
    action_items_json TEXT NOT NULL DEFAULT '[]',
    required_documents_json TEXT NOT NULL DEFAULT '[]',
    instructions_json TEXT NOT NULL DEFAULT '[]',
    verified INTEGER NOT NULL DEFAULT 1,
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS'))
);

CREATE TABLE IF NOT EXISTS Activity_Logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES Users (id) ON DELETE CASCADE,
    action_type TEXT NOT NULL,
    description TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS'))
);
"""


def _translate_sql_to_postgres(sql: str) -> tuple[str, bool]:
    """Translate the project's SQLite-flavored SQL queries to PostgreSQL syntax.

    Returns (pg_sql, appended_returning_id).
    """
    pg_sql = sql.strip()

    # Handle SQLite `datetime('now')`
    pg_sql = re.sub(
        r"datetime\(\s*'now'\s*\)",
        "TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')",
        pg_sql,
        flags=re.IGNORECASE,
    )

    # Handle SQLite `INSERT OR IGNORE INTO ...` -> `INSERT INTO ... ON CONFLICT DO NOTHING`
    is_insert_or_ignore = bool(re.match(r"^\s*INSERT\s+OR\s+IGNORE\s+INTO\b", pg_sql, re.IGNORECASE))
    if is_insert_or_ignore:
        pg_sql = re.sub(
            r"^\s*INSERT\s+OR\s+IGNORE\s+INTO\b",
            "INSERT INTO",
            pg_sql,
            flags=re.IGNORECASE,
        )
        if not re.search(r"\bON\s+CONFLICT\b", pg_sql, re.IGNORECASE):
            pg_sql = pg_sql.rstrip(";") + " ON CONFLICT DO NOTHING"

    # Replace `?` placeholders outside single-quoted string literals with `%s`
    out = []
    in_single = False
    i = 0
    while i < len(pg_sql):
        ch = pg_sql[i]
        if ch == "'":
            if in_single and i + 1 < len(pg_sql) and pg_sql[i + 1] == "'":
                out.append("''")
                i += 2
                continue
            in_single = not in_single
            out.append(ch)
        elif ch == "%" and not in_single:
            out.append("%%")
        elif ch == "?" and not in_single:
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    pg_sql = "".join(out)

    # Append RETURNING id on normal INSERT statements so cursor.lastrowid works identically
    appended_returning = False
    is_insert = bool(re.match(r"^\s*INSERT\s+INTO\b", pg_sql, re.IGNORECASE))
    has_returning = bool(re.search(r"\bRETURNING\b", pg_sql, re.IGNORECASE))
    has_do_nothing = bool(re.search(r"\bDO\s+NOTHING\b", pg_sql, re.IGNORECASE))
    if is_insert and not has_returning and not has_do_nothing:
        pg_sql = pg_sql.rstrip(";") + " RETURNING id"
        appended_returning = True

    return pg_sql, appended_returning


class _PostgresCursorAdapter:
    """Thin wrapper giving psycopg cursors a sqlite3-compatible `lastrowid` interface."""

    def __init__(self, cursor, appended_returning: bool):
        self._cursor = cursor
        self.lastrowid = None
        if appended_returning:
            row = cursor.fetchone()
            if row and "id" in row:
                self.lastrowid = row["id"]

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    def __getattr__(self, item):
        return getattr(self._cursor, item)


class _PostgresConnectionAdapter:
    """Thin sqlite3-compatible wrapper around a psycopg PostgreSQL connection."""

    def __init__(self, conn, psycopg_module):
        self._conn = conn
        self._psycopg = psycopg_module

    def execute(self, sql: str, params=()):
        pg_sql, appended_returning = _translate_sql_to_postgres(sql)
        cur = self._conn.cursor()
        try:
            cur.execute(pg_sql, tuple(params) if params is not None else ())
        except self._psycopg.IntegrityError as exc:
            # Keep route-level `except sqlite3.IntegrityError:` working identically
            raise sqlite3.IntegrityError(str(exc)) from exc
        except self._psycopg.Error as exc:
            raise sqlite3.Error(str(exc)) from exc
        return _PostgresCursorAdapter(cur, appended_returning)

    def executescript(self, script: str):
        cur = self._conn.cursor()
        cur.execute(script)
        return cur

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def is_postgres() -> bool:
    """Return True when the app is configured to use PostgreSQL via DATABASE_URL."""
    return bool(current_app.config.get("DATABASE_URL"))


def _ensure_notice_columns_sqlite(db: sqlite3.Connection) -> None:
    """Safely upgrade existing local SQLite DBs without losing rows."""
    existing = {
        row["name"] for row in db.execute("PRAGMA table_info(Uploaded_Notices)").fetchall()
    }
    additions = [
        ("filename", "TEXT NOT NULL DEFAULT ''"),
        ("page_count", "INTEGER NOT NULL DEFAULT 1"),
        ("pages_json", "TEXT NOT NULL DEFAULT '[]'"),
        ("required_documents_json", "TEXT NOT NULL DEFAULT '[]'"),
        ("instructions_json", "TEXT NOT NULL DEFAULT '[]'"),
        ("verified", "INTEGER NOT NULL DEFAULT 1"),
    ]
    for col, col_def in additions:
        if col not in existing:
            db.execute(f"ALTER TABLE Uploaded_Notices ADD COLUMN {col} {col_def}")


def log_activity(user_id: int | None, action_type: str, description: str) -> None:
    """Record a lightweight user activity event for the Student Dashboard timeline."""
    try:
        db = get_db()
        db.execute(
            """
            INSERT INTO Activity_Logs (user_id, action_type, description)
            VALUES (?, ?, ?)
            """,
            (user_id, action_type[:60], description[:260]),
        )
        db.commit()
    except sqlite3.Error:
        pass


def get_db():
    """Return a per-request PostgreSQL adapter or SQLite connection."""
    if "db" not in g:
        db_url = current_app.config.get("DATABASE_URL")
        if db_url:
            import psycopg
            from psycopg.rows import dict_row

            # prepare_threshold=None ensures full compatibility with Neon pooled (PgBouncer) & direct URLs
            raw_conn = psycopg.connect(db_url, row_factory=dict_row, prepare_threshold=None)
            g.db = _PostgresConnectionAdapter(raw_conn, psycopg)
        else:
            db_path = Path(current_app.config["DATABASE_PATH"])
            db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            g.db = conn
    return g.db


def close_db(_error=None) -> None:
    """Close the per-request database connection if opened."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Create all FuturePath AI database tables (PostgreSQL or SQLite)."""
    db = get_db()
    if is_postgres():
        db.executescript(POSTGRES_SCHEMA_SQL)
    else:
        db.executescript(SCHEMA_SQL)
        _ensure_notice_columns_sqlite(db)
    db.commit()


def init_app(app) -> None:
    """Attach DB teardown and CLI initialization helper to the Flask app."""
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command():
        """Initialize the database schema and load clearly labelled sample data."""
        from backend.seed import seed_sample_data

        init_db()
        seed_sample_data()
        engine_label = "PostgreSQL" if is_postgres() else "SQLite"
        print(f"FuturePath AI ({engine_label}) database initialized with sample data.")
