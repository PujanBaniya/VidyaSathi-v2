
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.app.services.chat_history import (
    create_student,
    get_student,
)

router = APIRouter(
    prefix="/api/students",
    tags=["Students"]
)


class StudentCreateRequest(BaseModel):
    display_name: Optional[str] = None


@router.post("")
def register_student(request: StudentCreateRequest):
    try:
        student = create_student(request.display_name)

        return {
            "success": True,
            "message": "Student registered successfully",
            "student": student
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Student registration failed: {str(e)}"
        )


@router.get("/{student_id}")
def read_student(student_id: str):
    student = get_student(student_id)

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return {
        "success": True,
        "student": student
    }
