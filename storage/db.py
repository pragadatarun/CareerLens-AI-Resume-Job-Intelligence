"""Privacy-first SQLite persistence for CareerLens.

By default, uploaded resumes and embeddings stay strictly in memory for the active
session. Data is only persisted to SQLite when the user explicitly opts in to save
an analysis summary (without storing raw resume text or personal contact info).
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "careerlens_sessions.db"


@dataclass(frozen=True)
class SavedSessionSummary:
    """Minimal, non-PII summary of an explicitly saved analysis session."""

    session_id: int
    created_at: str
    job_title: str
    overall_score: float
    semantic_score: float
    skill_score: float
    tfidf_score: float
    match_band: str
    matched_count: int
    partial_count: int
    missing_count: int
    total_ms: float


class SessionStore:
    """Manages indexed SQLite storage with explicit user-consent save and wipe controls."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS saved_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    job_title TEXT NOT NULL,
                    overall_score REAL NOT NULL,
                    semantic_score REAL NOT NULL,
                    skill_score REAL NOT NULL,
                    tfidf_score REAL NOT NULL,
                    match_band TEXT NOT NULL,
                    matched_count INTEGER NOT NULL,
                    partial_count INTEGER NOT NULL,
                    missing_count INTEGER NOT NULL,
                    top_missing_skills TEXT NOT NULL,
                    total_ms REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_saved_sessions_created
                ON saved_sessions (created_at DESC)
                """
            )

    def save_session_summary(
        self,
        *,
        job_title: str,
        overall_score: float,
        semantic_score: float,
        skill_score: float,
        tfidf_score: float,
        match_band: str,
        matched_count: int,
        partial_count: int,
        missing_count: int,
        top_missing_skills: list[str],
        total_ms: float,
        user_consented: bool,
    ) -> int | None:
        """Persist a minimal summary ONLY when user_consented is True."""
        if not user_consented:
            return None

        created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        clean_title = (job_title or "Target Role").strip()[:120]
        missing_json = json.dumps(top_missing_skills[:10])

        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO saved_sessions (
                    created_at, job_title, overall_score, semantic_score,
                    skill_score, tfidf_score, match_band, matched_count,
                    partial_count, missing_count, top_missing_skills, total_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    created_at,
                    clean_title,
                    round(overall_score, 2),
                    round(semantic_score, 2),
                    round(skill_score, 2),
                    round(tfidf_score, 2),
                    match_band,
                    int(matched_count),
                    int(partial_count),
                    int(missing_count),
                    missing_json,
                    round(total_ms, 2),
                ),
            )
            return int(cur.lastrowid)

    def list_recent_sessions(self, limit: int = 10) -> list[SavedSessionSummary]:
        """Fetch recent explicitly saved analysis summaries."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, created_at, job_title, overall_score, semantic_score,
                       skill_score, tfidf_score, match_band, matched_count,
                       partial_count, missing_count, total_ms
                FROM saved_sessions
                ORDER BY id DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()

        return [
            SavedSessionSummary(
                session_id=int(r["id"]),
                created_at=str(r["created_at"]),
                job_title=str(r["job_title"]),
                overall_score=float(r["overall_score"]),
                semantic_score=float(r["semantic_score"]),
                skill_score=float(r["skill_score"]),
                tfidf_score=float(r["tfidf_score"]),
                match_band=str(r["match_band"]),
                matched_count=int(r["matched_count"]),
                partial_count=int(r["partial_count"]),
                missing_count=int(r["missing_count"]),
                total_ms=float(r["total_ms"]),
            )
            for r in rows
        ]

    def delete_session(self, session_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM saved_sessions WHERE id = ?", (int(session_id),))

    def clear_all_sessions(self) -> int:
        """Delete all saved session records and return the number deleted."""
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM saved_sessions")
            return int(cur.rowcount)
