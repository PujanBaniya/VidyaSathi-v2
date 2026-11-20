

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from backend.app.quiz.models import (
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizQuestion,
    GeneratedQuestion,
    QuizSubmissionRequest,
    QuizResultResponse,
)

from backend.app.quiz.generator import generate_quiz
from backend.app.quiz.evaluator import evaluate_quiz

from backend.app.quiz.storage import (
    save_quiz,
    get_quiz,
    save_quiz_result_once,
)


router = APIRouter(
    prefix="/api/quiz",
    tags=["Quiz"]
)


# --------------------------------------------------
# Helper: Convert Pydantic models into dictionaries
# --------------------------------------------------

def to_dict(data):
    if hasattr(data, "model_dump"):
        return data.model_dump()

    if hasattr(data, "dict"):
        return data.dict()

    return data


# --------------------------------------------------
# Helper: Validate generated quiz
# --------------------------------------------------

def validate_generated_quiz(generated_quiz, expected_count):

    if not isinstance(generated_quiz, dict):
        raise ValueError("Generated quiz must be a dictionary.")

    quiz_id = generated_quiz.get("quiz_id")
    topic = generated_quiz.get("topic")
    difficulty = generated_quiz.get("difficulty")

    public_questions = generated_quiz.get("questions")
    answer_key = generated_quiz.get("answer_key")

    if not quiz_id:
        raise ValueError("Generated quiz has no quiz_id.")

    if not topic or not difficulty:
        raise ValueError("Quiz topic or difficulty is missing.")

    if not isinstance(public_questions, list):
        raise ValueError("Quiz questions must be a list.")

    if not isinstance(answer_key, list):
        raise ValueError("Quiz answer key must be a list.")

    if len(public_questions) != expected_count:
        raise ValueError(
            f"Expected {expected_count} questions, "
            f"but received {len(public_questions)}."
        )

    if len(answer_key) != expected_count:
        raise ValueError(
            f"Expected {expected_count} answer keys, "
            f"but received {len(answer_key)}."
        )

    # Validate public questions
    validated_questions = [
        QuizQuestion.model_validate(question)
        for question in public_questions
    ]

    # Validate private answer keys
    validated_answer_key = [
        GeneratedQuestion.model_validate(question)
        for question in answer_key
    ]

    public_ids = [
        question.question_id
        for question in validated_questions
    ]

    answer_ids = [
        question.question_id
        for question in validated_answer_key
    ]

    if len(set(public_ids)) != len(public_ids):
        raise ValueError("Duplicate question IDs in public questions.")

    if len(set(answer_ids)) != len(answer_ids):
        raise ValueError("Duplicate question IDs in answer key.")

    if set(public_ids) != set(answer_ids):
        raise ValueError(
            "Public question IDs do not match answer key IDs."
        )

    return {
        "quiz_id": quiz_id,
        "topic": topic,
        "difficulty": difficulty,
        "questions": [
            to_dict(question)
            for question in validated_questions
        ],
        "answer_key": [
            to_dict(question)
            for question in validated_answer_key
        ],
    }


# --------------------------------------------------
# 1. GENERATE QUIZ
# --------------------------------------------------

@router.post(
    "/generate",
    response_model=QuizGenerateResponse
)
def create_quiz(request: QuizGenerateRequest):

    try:

        # Generate questions using RAG context
        generated_quiz = generate_quiz(
            topic=request.topic,
            num_questions=request.num_questions,
            difficulty=request.difficulty,
        )

        # Validate generated questions and answer key
        quiz_data = validate_generated_quiz(
            generated_quiz,
            request.num_questions
        )

        # Store answer key privately in SQLite
        save_quiz(
            quiz_id=quiz_data["quiz_id"],
            topic=quiz_data["topic"],
            difficulty=quiz_data["difficulty"],
            answer_key=quiz_data["answer_key"],
        )

        # Return questions without exposing correct answers
        return QuizGenerateResponse(
            success=True,
            quiz_id=quiz_data["quiz_id"],
            topic=quiz_data["topic"],
            difficulty=quiz_data["difficulty"],
            questions=quiz_data["questions"],
        )

    except (ValueError, ValidationError) as e:

        raise HTTPException(
            status_code=422,
            detail=f"Quiz validation failed: {str(e)}"
        )

    except HTTPException:
        raise

    except Exception as e:

        print(f"Quiz generation error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to generate quiz."
        )


# --------------------------------------------------
# 2. SUBMIT QUIZ
# --------------------------------------------------

@router.post(
    "/submit",
    response_model=QuizResultResponse
)
def submit_quiz(request: QuizSubmissionRequest):

    try:

        # Retrieve quiz and private answer key
        quiz = get_quiz(request.quiz_id)

        if quiz is None:

            raise HTTPException(
                status_code=404,
                detail="Quiz not found. Check the quiz_id."
            )

        # Prevent multiple submissions
        if quiz.get("submitted_at") is not None:

            raise HTTPException(
                status_code=409,
                detail="This quiz has already been submitted."
            )

        answer_key = quiz.get("answer_key")

        if not answer_key:

            raise HTTPException(
                status_code=500,
                detail="Quiz answer key is missing."
            )

        # Evaluate student answers
        result = evaluate_quiz(
            answer_key=answer_key,
            student_answers=request.answers,
            quiz_id=request.quiz_id,
        )

        result_data = to_dict(result)

        # Validate result before saving
        validated_result = QuizResultResponse.model_validate(
            result_data
        )

        result_data = to_dict(validated_result)

        # Save result permanently in SQLite
        saved = save_quiz_result_once(
            request.quiz_id,
            result_data
        )

        if not saved:

            raise HTTPException(
                status_code=409,
                detail="This quiz has already been submitted."
            )

        return result_data

    except HTTPException:
        raise

    except (ValueError, ValidationError) as e:

        raise HTTPException(
            status_code=422,
            detail=f"Submission validation failed: {str(e)}"
        )

    except Exception as e:

        print(f"Quiz submission error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to evaluate quiz submission."
        )


# --------------------------------------------------
# 3. RETRIEVE SAVED QUIZ RESULT
# --------------------------------------------------

@router.get(
    "/{quiz_id}/result",
    response_model=QuizResultResponse
)
def retrieve_quiz_result(quiz_id: str):

    try:

        # Retrieve quiz directly from SQLite
        quiz = get_quiz(quiz_id)

        if quiz is None:

            raise HTTPException(
                status_code=404,
                detail=f"Quiz {quiz_id} was not found in the database."
            )

        # Read saved result from the retrieved quiz
        result = quiz.get("result")

        if result is None:

            raise HTTPException(
                status_code=404,
                detail="Quiz exists, but no submission result has been saved."
            )

        # Validate stored result
        validated_result = QuizResultResponse.model_validate(
            result
        )

        return validated_result

    except HTTPException:
        raise

    except (ValueError, ValidationError) as e:

        raise HTTPException(
            status_code=500,
            detail=f"Stored quiz result is invalid: {str(e)}"
        )

    except Exception as e:

        print(f"Quiz result retrieval error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve quiz result."
        )
