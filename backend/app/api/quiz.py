
from fastapi import APIRouter, HTTPException

from backend.app.quiz.generator import generate_quiz
from backend.app.quiz.evaluator import evaluate_quiz
from backend.app.quiz.models import (
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizSubmissionRequest,
    QuizResultResponse,
)

router = APIRouter(
    prefix="/api/quiz",
    tags=["Quiz"],
)

# Temporary in-memory answer-key storage.
# Answer keys are never returned by the generate endpoint.
QUIZ_ANSWER_KEYS = {}


@router.post(
    "/generate",
    response_model=QuizGenerateResponse
)
def create_quiz(request: QuizGenerateRequest):

    try:
        generated_quiz = generate_quiz(
            topic=request.topic,
            num_questions=request.num_questions,
            difficulty=request.difficulty,
        )

        quiz_id = generated_quiz["quiz_id"]

        # Store correct answers securely on the backend.
        QUIZ_ANSWER_KEYS[quiz_id] = generated_quiz["answer_key"]

        # Return only questions and options to the student.
        return {
            "success": True,
            "quiz_id": quiz_id,
            "topic": generated_quiz["topic"],
            "difficulty": generated_quiz["difficulty"],
            "questions": generated_quiz["questions"],
        }

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Quiz generation failed. Please try again.",
        )


@router.post(
    "/submit",
    response_model=QuizResultResponse
)
def submit_quiz(request: QuizSubmissionRequest):

    # Check whether this quiz exists.
    answer_key = QUIZ_ANSWER_KEYS.get(request.quiz_id)

    if answer_key is None:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found or expired. Please generate a new quiz.",
        )

    try:
        result = evaluate_quiz(
            answer_key=answer_key,
            student_answers=request.answers,
            quiz_id=request.quiz_id,
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Quiz evaluation failed.",
        )
