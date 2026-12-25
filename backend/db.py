"""SQLite database connection, schema initialization, and helpers."""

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


def _ensure_notice_columns(db: sqlite3.Connection) -> None:
    """Safely upgrade existing Phase 2/3 SQLite DBs without losing rows."""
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


def get_db() -> sqlite3.Connection:
    """Return a per-request SQLite connection with foreign keys enabled."""
    if "db" not in g:
        db_path = Path(current_app.config["DATABASE_PATH"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


def close_db(_error=None) -> None:
    """Close the per-request SQLite connection if opened."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Create all FuturePath AI database tables if they do not exist."""
    db = get_db()
    db.executescript(SCHEMA_SQL)
    _ensure_notice_columns(db)
    db.commit()


def init_app(app) -> None:
    """Attach DB teardown and CLI initialization helper to the Flask app."""
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command():
        """Initialize the SQLite schema and load clearly labelled sample data."""
        from backend.seed import seed_sample_data

        init_db()
        seed_sample_data()
        print("FuturePath AI database initialized with sample data.")
