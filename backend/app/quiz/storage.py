
# import json
# import os
# import sqlite3

# from contextlib import closing
# from datetime import datetime, timezone
# from pathlib import Path


# # Database location:
# # backend/quiz_data.db
# DEFAULT_DB_PATH = (
#     Path(__file__).resolve().parents[2] / "quiz_data.db"
# )

# DB_PATH = Path(
#     os.getenv("VIDYASATHI_QUIZ_DB", str(DEFAULT_DB_PATH))
# )


# def get_connection():
#     """Create a SQLite database connection."""

#     DB_PATH.parent.mkdir(parents=True, exist_ok=True)

#     connection = sqlite3.connect(
#         str(DB_PATH),
#         timeout=30,
#     )

#     connection.row_factory = sqlite3.Row
#     connection.execute("PRAGMA busy_timeout = 30000")

#     return connection


# def init_db():
#     """Create the quizzes table if it does not exist."""

#     with closing(get_connection()) as connection:
#         with connection:
#             connection.execute(
#                 """
#                 CREATE TABLE IF NOT EXISTS quizzes (
#                     quiz_id TEXT PRIMARY KEY,
#                     topic TEXT NOT NULL,
#                     difficulty TEXT NOT NULL,
#                     answer_key_json TEXT NOT NULL,
#                     created_at TEXT NOT NULL,
#                     submitted_at TEXT,
#                     result_json TEXT
#                 )
#                 """
#             )

#             connection.execute(
#                 """
#                 CREATE INDEX IF NOT EXISTS
#                 idx_quizzes_created_at
#                 ON quizzes(created_at)
#                 """
#             )


# def save_quiz(
#     quiz_id: str,
#     topic: str,
#     difficulty: str,
#     answer_key: list,
# ):
#     """Persist a quiz and its private answer key."""

#     answer_key_json = json.dumps(
#         answer_key,
#         ensure_ascii=False,
#     )

#     created_at = datetime.now(
#         timezone.utc
#     ).isoformat()

#     with closing(get_connection()) as connection:
#         with connection:
#             connection.execute(
#                 """
#                 INSERT INTO quizzes (
#                     quiz_id,
#                     topic,
#                     difficulty,
#                     answer_key_json,
#                     created_at
#                 )
#                 VALUES (?, ?, ?, ?, ?)
#                 """,
#                 (
#                     quiz_id,
#                     topic,
#                     difficulty,
#                     answer_key_json,
#                     created_at,
#                 ),
#             )


# def get_quiz(quiz_id: str):
#     """Retrieve a quiz and its submission status."""

#     with closing(get_connection()) as connection:
#         row = connection.execute(
#             """
#             SELECT
#                 quiz_id,
#                 topic,
#                 difficulty,
#                 answer_key_json,
#                 created_at,
#                 submitted_at,
#                 result_json
#             FROM quizzes
#             WHERE quiz_id = ?
#             """,
#             (quiz_id,),
#         ).fetchone()

#     if row is None:
#         return None

#     return {
#         "quiz_id": row["quiz_id"],
#         "topic": row["topic"],
#         "difficulty": row["difficulty"],
#         "answer_key": json.loads(row["answer_key_json"]),
#         "created_at": row["created_at"],
#         "submitted_at": row["submitted_at"],
#         "result": (
#             json.loads(row["result_json"])
#             if row["result_json"]
#             else None
#         ),
#     }


# def save_quiz_result_once(
#     quiz_id: str,
#     result: dict,
# ) -> bool:
#     """
#     Save a quiz result only if the quiz has not
#     already been submitted.

#     Returns:
#         True: result was saved.
#         False: quiz was already submitted or missing.
#     """

#     result_json = json.dumps(
#         result,
#         ensure_ascii=False,
#     )

#     submitted_at = datetime.now(
#         timezone.utc
#     ).isoformat()

#     with closing(get_connection()) as connection:
#         with connection:
#             cursor = connection.execute(
#                 """
#                 UPDATE quizzes
#                 SET
#                     submitted_at = ?,
#                     result_json = ?
#                 WHERE
#                     quiz_id = ?
#                     AND submitted_at IS NULL
#                 """,
#                 (
#                     submitted_at,
#                     result_json,
#                     quiz_id,
#                 ),
#             )

#             return cursor.rowcount == 1


# def get_quiz_result(quiz_id: str):
#     quiz = get_quiz(quiz_id)

#     if quiz is None or quiz["result"] is None:
#         return None

#     return quiz["result"]

# # Initialize the database when this module is imported.
# init_db()

import json
import os
import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_DB_PATH = (
    Path(__file__).resolve().parents[2] / "quiz_data.db"
)

DB_PATH = Path(
    os.getenv("VIDYASATHI_QUIZ_DB", str(DEFAULT_DB_PATH))
)


def get_connection():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")

    return connection


def init_db():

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

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_quizzes_created_at
                ON quizzes(created_at)
            """)

            # Migrate existing databases safely.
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
                CREATE INDEX IF NOT EXISTS idx_quizzes_student_id
                ON quizzes(student_id)
            """)


def save_quiz(
    quiz_id,
    topic,
    difficulty,
    answer_key,
    student_id,
):

    answer_key_json = json.dumps(
        answer_key,
        ensure_ascii=False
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

    result_json = json.dumps(
        result,
        ensure_ascii=False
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


# Initialize database and apply migrations on import.
init_db()
