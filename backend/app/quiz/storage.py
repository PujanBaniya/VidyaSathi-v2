
import json
import os
import sqlite3

from collections import defaultdict
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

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


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def init_db():
    """Create database tables and apply safe migrations."""

    with closing(get_connection()) as connection:
        with connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS quizzes (
                    quiz_id TEXT PRIMARY KEY,
                    topic TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    answer_key_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    submitted_at TEXT,
                    result_json TEXT
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    student_id TEXT PRIMARY KEY,
                    total_quizzes INTEGER NOT NULL DEFAULT 0,
                    total_questions INTEGER NOT NULL DEFAULT 0,
                    correct_answers INTEGER NOT NULL DEFAULT 0,
                    proficiency_score REAL NOT NULL DEFAULT 50.0,
                    current_difficulty TEXT NOT NULL DEFAULT 'medium',
                    last_topic TEXT,
                    last_quiz_score REAL,
                    updated_at TEXT NOT NULL
                )
            """)

            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(quizzes)"
                ).fetchall()
            }

            if "student_id" not in columns:
                connection.execute("""
                    ALTER TABLE quizzes
                    ADD COLUMN student_id TEXT
                """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_quizzes_created_at
                ON quizzes(created_at)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_quizzes_student_id
                ON quizzes(student_id)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_quizzes_submitted_at
                ON quizzes(submitted_at)
            """)


# --------------------------------------------------
# QUIZ STORAGE
# --------------------------------------------------

def save_quiz(
    quiz_id,
    topic,
    difficulty,
    answer_key,
    student_id,
):
    """Save a generated quiz and its private answer key."""

    answer_key_json = json.dumps(
        answer_key,
        ensure_ascii=False,
    )

    created_at = datetime.now(timezone.utc).isoformat()

    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""
                INSERT INTO quizzes (
                    quiz_id,
                    topic,
                    difficulty,
                    answer_key_json,
                    created_at,
                    student_id
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                quiz_id,
                topic,
                difficulty,
                answer_key_json,
                created_at,
                student_id,
            ))


def get_quiz(quiz_id):
    """Retrieve a quiz, its answer key, and submission result."""

    with closing(get_connection()) as connection:
        row = connection.execute("""
            SELECT
                quiz_id,
                topic,
                difficulty,
                answer_key_json,
                created_at,
                submitted_at,
                result_json,
                student_id
            FROM quizzes
            WHERE quiz_id = ?
        """, (quiz_id,)).fetchone()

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
        "student_id": row["student_id"],
    }


def save_quiz_result_once(quiz_id, result):
    """Save a quiz result only if it has not already been submitted."""

    result_json = json.dumps(
        result,
        ensure_ascii=False,
    )

    submitted_at = datetime.now(timezone.utc).isoformat()

    with closing(get_connection()) as connection:
        with connection:
            cursor = connection.execute("""
                UPDATE quizzes
                SET submitted_at = ?, result_json = ?
                WHERE quiz_id = ?
                AND submitted_at IS NULL
            """, (
                submitted_at,
                result_json,
                quiz_id,
            ))

            return cursor.rowcount == 1


# --------------------------------------------------
# STUDENT PROFILE STORAGE
# --------------------------------------------------

def create_student(student_id):
    """Create a student profile if it does not exist."""

    updated_at = datetime.now(timezone.utc).isoformat()

    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""
                INSERT OR IGNORE INTO students (
                    student_id,
                    total_quizzes,
                    total_questions,
                    correct_answers,
                    proficiency_score,
                    current_difficulty,
                    updated_at
                )
                VALUES (?, 0, 0, 0, 50.0, 'medium', ?)
            """, (
                student_id,
                updated_at,
            ))


def get_student(student_id):
    """Retrieve a student profile."""

    with closing(get_connection()) as connection:
        row = connection.execute("""
            SELECT *
            FROM students
            WHERE student_id = ?
        """, (student_id,)).fetchone()

    if row is None:
        return None

    return dict(row)


def update_student(student_id, profile):
    """Update a student's adaptive learning profile."""

    updated_at = datetime.now(timezone.utc).isoformat()

    with closing(get_connection()) as connection:
        with connection:
            cursor = connection.execute("""
                UPDATE students
                SET
                    total_quizzes = ?,
                    total_questions = ?,
                    correct_answers = ?,
                    proficiency_score = ?,
                    current_difficulty = ?,
                    last_topic = ?,
                    last_quiz_score = ?,
                    updated_at = ?
                WHERE student_id = ?
            """, (
                profile["total_quizzes"],
                profile["total_questions"],
                profile["correct_answers"],
                profile["proficiency_score"],
                profile["current_difficulty"],
                profile["last_topic"],
                profile["last_quiz_score"],
                updated_at,
                student_id,
            ))

            if cursor.rowcount != 1:
                raise ValueError("Student profile not found.")


# --------------------------------------------------
# QUIZ HISTORY AND ANALYTICS
# --------------------------------------------------

def _get_completed_quizzes(student_id):
    """
    Retrieve submitted quizzes for one student.

    Unsubmitted quizzes are excluded from performance analytics.
    """

    with closing(get_connection()) as connection:
        rows = connection.execute("""
            SELECT
                quiz_id,
                topic,
                difficulty,
                created_at,
                submitted_at,
                result_json
            FROM quizzes
            WHERE student_id = ?
              AND submitted_at IS NOT NULL
              AND result_json IS NOT NULL
            ORDER BY submitted_at ASC
        """, (student_id,)).fetchall()

    completed_quizzes = []

    for row in rows:
        result = json.loads(row["result_json"])

        completed_quizzes.append({
            "quiz_id": row["quiz_id"],
            "topic": row["topic"],
            "difficulty": row["difficulty"],
            "created_at": row["created_at"],
            "submitted_at": row["submitted_at"],
            "total_questions": result.get("total_questions", 0),
            "correct_answers": result.get("correct_answers", 0),
            "incorrect_answers": result.get("incorrect_answers", 0),
            "unanswered_questions": result.get(
                "unanswered_questions", 0
            ),
            "score_percentage": result.get("score_percentage", 0),
        })

    return completed_quizzes


def get_student_quiz_history(student_id, limit=20):
    """
    Return the latest completed quiz attempts.

    The newest attempt appears first.
    """

    if not 1 <= limit <= 100:
        raise ValueError("History limit must be between 1 and 100.")

    history = _get_completed_quizzes(student_id)

    history.reverse()

    return {
        "student_id": student_id,
        "total_attempts": len(history),
        "history": history[:limit],
    }


def get_student_topic_performance(student_id):
    """
    Calculate performance separately for every topic.

    Accuracy is weighted by the number of questions.
    Average score is the arithmetic mean of quiz scores.
    """

    history = _get_completed_quizzes(student_id)

    topic_stats = defaultdict(lambda: {
        "total_quizzes": 0,
        "total_questions": 0,
        "correct_answers": 0,
        "incorrect_answers": 0,
        "unanswered_questions": 0,
        "total_score": 0.0,
        "latest_score": 0.0,
        "latest_attempt": None,
    })

    for attempt in history:
        topic = attempt["topic"]
        stats = topic_stats[topic]

        stats["total_quizzes"] += 1
        stats["total_questions"] += attempt["total_questions"]
        stats["correct_answers"] += attempt["correct_answers"]
        stats["incorrect_answers"] += attempt["incorrect_answers"]
        stats["unanswered_questions"] += attempt[
            "unanswered_questions"
        ]
        stats["total_score"] += float(
            attempt["score_percentage"] or 0
        )
        stats["latest_score"] = float(
            attempt["score_percentage"] or 0
        )
        stats["latest_attempt"] = attempt["submitted_at"]

    results = []

    for topic, stats in topic_stats.items():

        total_questions = stats["total_questions"]
        total_quizzes = stats["total_quizzes"]

        accuracy = (
            stats["correct_answers"] / total_questions * 100
            if total_questions > 0
            else 0
        )

        average_score = (
            stats["total_score"] / total_quizzes
            if total_quizzes > 0
            else 0
        )

        results.append({
            "topic": topic,
            "total_quizzes": total_quizzes,
            "total_questions": total_questions,
            "correct_answers": stats["correct_answers"],
            "incorrect_answers": stats["incorrect_answers"],
            "unanswered_questions": stats["unanswered_questions"],
            "accuracy": round(accuracy, 2),
            "average_score": round(average_score, 2),
            "latest_score": round(stats["latest_score"], 2),
            "latest_attempt": stats["latest_attempt"],
        })

    # Weakest topic first.
    results.sort(key=lambda item: item["accuracy"])

    return {
        "student_id": student_id,
        "topics": results,
    }


def get_student_progress(student_id, limit=100):
    """
    Return quiz scores in chronological order for a progress chart.
    """

    if not 1 <= limit <= 100:
        raise ValueError("Progress limit must be between 1 and 100.")

    history = _get_completed_quizzes(student_id)

    # Keep the latest attempts, then restore chronological order.
    history = history[-limit:]

    progress = []

    for index, attempt in enumerate(history, start=1):
        progress.append({
            "attempt_number": index,
            "quiz_id": attempt["quiz_id"],
            "topic": attempt["topic"],
            "difficulty": attempt["difficulty"],
            "submitted_at": attempt["submitted_at"],
            "score_percentage": attempt["score_percentage"],
        })

    return {
        "student_id": student_id,
        "total_attempts": len(history),
        "progress": progress,
    }


# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

init_db()
