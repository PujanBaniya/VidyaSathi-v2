
import json
import os
import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


# Database location:
# backend/quiz_data.db
DEFAULT_DB_PATH = (
    Path(__file__).resolve().parents[2] / "quiz_data.db"
)

DB_PATH = Path(
    os.getenv("VIDYASATHI_QUIZ_DB", str(DEFAULT_DB_PATH))
)


def get_connection():
    """Create a SQLite database connection."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30,
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")

    return connection


def init_db():
    """Create the quizzes table if it does not exist."""

    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS quizzes (
                    quiz_id TEXT PRIMARY KEY,
                    topic TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    answer_key_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    submitted_at TEXT,
                    result_json TEXT
                )
                """
            )

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_quizzes_created_at
                ON quizzes(created_at)
                """
            )


def save_quiz(
    quiz_id: str,
    topic: str,
    difficulty: str,
    answer_key: list,
):
    """Persist a quiz and its private answer key."""

    answer_key_json = json.dumps(
        answer_key,
        ensure_ascii=False,
    )

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO quizzes (
                    quiz_id,
                    topic,
                    difficulty,
                    answer_key_json,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    quiz_id,
                    topic,
                    difficulty,
                    answer_key_json,
                    created_at,
                ),
            )


def get_quiz(quiz_id: str):
    """Retrieve a quiz and its submission status."""

    with closing(get_connection()) as connection:
        row = connection.execute(
            """
            SELECT
                quiz_id,
                topic,
                difficulty,
                answer_key_json,
                created_at,
                submitted_at,
                result_json
            FROM quizzes
            WHERE quiz_id = ?
            """,
            (quiz_id,),
        ).fetchone()

    if row is None:
        return None

    return {
        "quiz_id": row["quiz_id"],
        "topic": row["topic"],
        "difficulty": row["difficulty"],
        "answer_key": json.loads(row["answer_key_json"]),
        "created_at": row["created_at"],
        "submitted_at": row["submitted_at"],
        "result": (
            json.loads(row["result_json"])
            if row["result_json"]
            else None
        ),
    }


def save_quiz_result_once(
    quiz_id: str,
    result: dict,
) -> bool:
    """
    Save a quiz result only if the quiz has not
    already been submitted.

    Returns:
        True: result was saved.
        False: quiz was already submitted or missing.
    """

    result_json = json.dumps(
        result,
        ensure_ascii=False,
    )

    submitted_at = datetime.now(
        timezone.utc
    ).isoformat()

    with closing(get_connection()) as connection:
        with connection:
            cursor = connection.execute(
                """
                UPDATE quizzes
                SET
                    submitted_at = ?,
                    result_json = ?
                WHERE
                    quiz_id = ?
                    AND submitted_at IS NULL
                """,
                (
                    submitted_at,
                    result_json,
                    quiz_id,
                ),
            )

            return cursor.rowcount == 1


def get_quiz_result(quiz_id: str):
    quiz = get_quiz(quiz_id)

    if quiz is None or quiz["result"] is None:
        return None

    return quiz["result"]

# Initialize the database when this module is imported.
init_db()
