
import uuid
import json

from backend.app.database.connection import get_connection


def create_student(display_name=None):
    student_id = str(uuid.uuid4())

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO students (student_id, display_name)
            VALUES (?, ?)
            """,
            (student_id, display_name),
        )

    return get_student(student_id)


def get_student(student_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT student_id, display_name, created_at
            FROM students
            WHERE student_id = ?
            """,
            (student_id,),
        ).fetchone()

    return dict(row) if row else None


def save_chat_turn(
    student_id,
    conversation_id,
    question,
    answer,
    visuals=None,
):
    """Save question, answer and associated visual metadata atomically."""

    question = question.strip()
    answer = answer.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    if not answer:
        raise ValueError("Assistant answer cannot be empty.")

    # Convert visuals into JSON-safe data.
    visuals = visuals or []

    visuals_json = json.dumps(
        visuals,
        ensure_ascii=False
    )

    with get_connection() as connection:

        # Validate student.
        student = connection.execute(
            """
            SELECT student_id
            FROM students
            WHERE student_id = ?
            """,
            (student_id,),
        ).fetchone()

        if student is None:
            raise ValueError("Student not found.")

        # Validate existing conversation or create a new one.
        if conversation_id:

            conversation = connection.execute(
                """
                SELECT conversation_id
                FROM conversations
                WHERE conversation_id = ?
                AND student_id = ?
                """,
                (conversation_id, student_id),
            ).fetchone()

            if conversation is None:
                raise ValueError(
                    "Conversation not found for this student."
                )

        else:
            conversation_id = str(uuid.uuid4())

            connection.execute(
                """
                INSERT INTO conversations (
                    conversation_id,
                    student_id,
                    title
                )
                VALUES (?, ?, ?)
                """,
                (
                    conversation_id,
                    student_id,
                    question[:60],
                ),
            )

        # Save student's question.
        connection.execute(
            """
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                visuals
            )
            VALUES (?, 'user', ?, '[]')
            """,
            (conversation_id, question),
        )

        # Save assistant's answer and its figures.
        connection.execute(
            """
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                visuals
            )
            VALUES (?, 'assistant', ?, ?)
            """,
            (
                conversation_id,
                answer,
                visuals_json,
            ),
        )

        # Update conversation activity.
        connection.execute(
            """
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        )

    return conversation_id


def get_student_conversations(student_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                c.conversation_id,
                c.title,
                c.created_at,
                c.updated_at,
                COUNT(m.message_id) AS message_count
            FROM conversations c
            LEFT JOIN messages m
                ON c.conversation_id = m.conversation_id
            WHERE c.student_id = ?
            GROUP BY
                c.conversation_id,
                c.title,
                c.created_at,
                c.updated_at
            ORDER BY c.updated_at DESC
            """,
            (student_id,),
        ).fetchall()

    return [dict(row) for row in rows]


def get_conversation_messages(student_id, conversation_id):
    with get_connection() as connection:

        conversation = connection.execute(
            """
            SELECT
                conversation_id,
                title,
                created_at,
                updated_at
            FROM conversations
            WHERE conversation_id = ?
            AND student_id = ?
            """,
            (conversation_id, student_id),
        ).fetchone()

        if conversation is None:
            return None

        messages = connection.execute(
            """
            SELECT
                message_id,
                role,
                content,
                visuals,
                created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY message_id ASC
            """,
            (conversation_id,),
        ).fetchall()

    restored_messages = []

    for message in messages:
        message_data = dict(message)

        # Decode stored JSON into a normal Python list.
        try:
            message_data["visuals"] = json.loads(
                message_data.get("visuals") or "[]"
            )
        except (json.JSONDecodeError, TypeError):
            message_data["visuals"] = []

        restored_messages.append(message_data)

    return {
        "conversation": dict(conversation),
        "messages": restored_messages,
    }


def delete_conversation(student_id, conversation_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM conversations
            WHERE conversation_id = ?
            AND student_id = ?
            """,
            (conversation_id, student_id),
        )

        return cursor.rowcount > 0
