
import logging

from fastapi import APIRouter, HTTPException

from backend.app.services.chat_history import (
    get_student,
    get_student_conversations,
    get_conversation_messages,
    delete_conversation,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/history",
    tags=["Chat History"],
)


# Get all conversations belonging to a student.
@router.get("/{student_id}")
def list_history(student_id: str):

    student = get_student(student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found.",
        )

    try:
        conversations = get_student_conversations(student_id)

        return {
            "success": True,
            "conversations": conversations,
        }

    except Exception:
        logger.exception("Failed to retrieve student chat history.")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve chat history.",
        )


# Get messages from a specific conversation.
@router.get("/{student_id}/{conversation_id}")
def read_history(student_id: str, conversation_id: str):

    result = get_conversation_messages(
        student_id,
        conversation_id,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found for this student.",
        )

    return {
        "success": True,
        **result,
    }


# Delete a specific conversation.
@router.delete("/{student_id}/{conversation_id}")
def remove_history(student_id: str, conversation_id: str):

    if get_student(student_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found.",
        )

    try:
        deleted = delete_conversation(
            student_id,
            conversation_id,
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

        return {
            "success": True,
            "message": "Conversation deleted successfully.",
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Failed to delete conversation.")

        raise HTTPException(
            status_code=500,
            detail="Could not delete conversation.",
        )
