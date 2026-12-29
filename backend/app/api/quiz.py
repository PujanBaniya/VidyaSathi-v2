
from fastapi import APIRouter, HTTPException, Query
from pydantic import ValidationError


from backend.app.quiz.models import (
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizQuestion,
    GeneratedQuestion,
    QuizSubmissionRequest,
    QuizResultResponse,
    StudentProfileResponse,
)

from backend.app.quiz.generator import generate_quiz
from backend.app.quiz.evaluator import evaluate_quiz

from backend.app.quiz.storage import (
    save_quiz,
    get_quiz,
    save_quiz_result_once,
    get_student_quiz_history,
    get_student_topic_performance,
    get_student_progress,
)

from backend.app.adaptive.profile import (
    get_or_create_student_profile,
    update_student_learning_profile,
)


router = APIRouter(
    prefix="/api/quiz",
    tags=["Quiz"]
)


def to_dict(data):

    if hasattr(data, "model_dump"):
        return data.model_dump()

    if hasattr(data, "dict"):
        return data.dict()

    return data


def validate_generated_quiz(generated_quiz, expected_count):

    if not isinstance(generated_quiz, dict):
        raise ValueError("Generated quiz must be a dictionary.")

    quiz_id = generated_quiz.get("quiz_id")
    topic = generated_quiz.get("topic")
    difficulty = generated_quiz.get("difficulty")

    public_questions = generated_quiz.get("questions")
    answer_key = generated_quiz.get("answer_key")

    if not quiz_id or not topic or not difficulty:
        raise ValueError("Generated quiz metadata is incomplete.")

    if not isinstance(public_questions, list):
        raise ValueError("Questions must be a list.")

    if not isinstance(answer_key, list):
        raise ValueError("Answer key must be a list.")

    if len(public_questions) != expected_count:
        raise ValueError("Generated question count is incorrect.")

    if len(answer_key) != expected_count:
        raise ValueError("Generated answer key count is incorrect.")

    validated_questions = [
        QuizQuestion.model_validate(question)
        for question in public_questions
    ]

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
        raise ValueError("Duplicate public question IDs.")

    if len(set(answer_ids)) != len(answer_ids):
        raise ValueError("Duplicate answer key IDs.")

    if set(public_ids) != set(answer_ids):
        raise ValueError("Public questions and answer key do not match.")

    return {
        "quiz_id": quiz_id,
        "topic": topic,
        "difficulty": difficulty,
        "questions": [to_dict(q) for q in validated_questions],
        "answer_key": [to_dict(q) for q in validated_answer_key],
    }


# --------------------------------------------------
# 1. GENERATE ADAPTIVE QUIZ
# --------------------------------------------------

@router.post(
    "/generate",
    response_model=QuizGenerateResponse
)
def create_quiz(request: QuizGenerateRequest):

    try:

        # Retrieve or automatically create student profile.
        profile = get_or_create_student_profile(
            request.student_id
        )

        # Use requested difficulty if provided.
        # Otherwise use the adaptive recommendation.
        selected_difficulty = (
            request.difficulty
            or profile["current_difficulty"]
        )

        generated_quiz = generate_quiz(
            topic=request.topic,
            num_questions=request.num_questions,
            difficulty=selected_difficulty,
        )

        quiz_data = validate_generated_quiz(
            generated_quiz,
            request.num_questions,
        )

        # Store quiz with its owner/student ID.
        save_quiz(
            quiz_id=quiz_data["quiz_id"],
            topic=quiz_data["topic"],
            difficulty=quiz_data["difficulty"],
            answer_key=quiz_data["answer_key"],
            student_id=request.student_id,
        )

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
            detail=str(e),
        )

    except Exception as e:

        print(f"Quiz generation error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to generate quiz.",
        )


# --------------------------------------------------
# 2. SUBMIT AND EVALUATE QUIZ
# --------------------------------------------------

@router.post(
    "/submit",
    response_model=QuizResultResponse
)
def submit_quiz(request: QuizSubmissionRequest):

    try:

        quiz = get_quiz(request.quiz_id)

        if quiz is None:

            raise HTTPException(
                status_code=404,
                detail="Quiz not found.",
            )

        if quiz.get("submitted_at") is not None:

            raise HTTPException(
                status_code=409,
                detail="Quiz has already been submitted.",
            )

        answer_key = quiz.get("answer_key")

        if not answer_key:

            raise HTTPException(
                status_code=500,
                detail="Quiz answer key is missing.",
            )

        # Evaluate submitted answers.
        result = evaluate_quiz(
            answer_key=answer_key,
            student_answers=request.answers,
            quiz_id=request.quiz_id,
        )

        result_data = to_dict(result)

        validated_result = QuizResultResponse.model_validate(
            result_data
        )

        result_data = to_dict(validated_result)

        # Save result once.
        saved = save_quiz_result_once(
            request.quiz_id,
            result_data,
        )

        if not saved:

            raise HTTPException(
                status_code=409,
                detail="Quiz has already been submitted.",
            )

        # Update adaptive profile after saving the result.
        student_id = quiz.get("student_id")

        if student_id:

            try:

                updated_profile = update_student_learning_profile(
                    student_id=student_id,
                    quiz_result=result_data,
                    topic=quiz["topic"],
                )

                print(
                    "Adaptive profile updated:",
                    updated_profile,
                )

            except Exception as profile_error:

                # Preserve successful quiz submission even if
                # profile updating encounters an error.
                print(
                    "Student profile update failed:",
                    profile_error,
                )

        return result_data

    except HTTPException:
        raise

    except (ValueError, ValidationError) as e:

        raise HTTPException(
            status_code=422,
            detail=str(e),
        )

    except Exception as e:

        print(f"Quiz submission error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to evaluate quiz.",
        )


# --------------------------------------------------
# 3. RETRIEVE QUIZ RESULT
# --------------------------------------------------

@router.get(
    "/{quiz_id}/result",
    response_model=QuizResultResponse
)
def retrieve_quiz_result(quiz_id: str):

    quiz = get_quiz(quiz_id)

    if quiz is None:

        raise HTTPException(
            status_code=404,
            detail="Quiz not found.",
        )

    result = quiz.get("result")

    if result is None:

        raise HTTPException(
            status_code=404,
            detail="Quiz has not been submitted yet.",
        )

    return result


# --------------------------------------------------
# 4. RETRIEVE STUDENT LEARNING PROFILE
# --------------------------------------------------

@router.get(
    "/students/{student_id}/profile",
    response_model=StudentProfileResponse
)
def retrieve_student_profile(student_id: str):

    try:

        profile = get_or_create_student_profile(student_id)

        return profile

    except Exception as e:

        print(f"Student profile retrieval error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve student profile.",
        )


# --------------------------------------------------
# 5. STUDENT QUIZ HISTORY
# --------------------------------------------------

@router.get("/students/{student_id}/history")
def retrieve_student_quiz_history(
    student_id: str,
    limit: int = Query(default=20, ge=1, le=100),
):
    """
    Retrieve the student's latest completed quiz attempts.
    """

    try:
        history = get_student_quiz_history(
            student_id=student_id,
            limit=limit,
        )

        return {
            "success": True,
            **history,
        }

    except ValueError as e:
        raise HTTPException(
            status_code=422,
            detail=str(e),
        )

    except Exception as e:
        print(f"Quiz history retrieval error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve quiz history.",
        )


# --------------------------------------------------
# 6. STUDENT TOPIC-WISE PERFORMANCE
# --------------------------------------------------

@router.get("/students/{student_id}/topic-performance")
def retrieve_topic_performance(student_id: str):
    """
    Retrieve accuracy and performance for each topic.
    """

    try:
        performance = get_student_topic_performance(
            student_id=student_id,
        )

        return {
            "success": True,
            **performance,
        }

    except Exception as e:
        print(f"Topic performance retrieval error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve topic performance.",
        )


# --------------------------------------------------
# 7. STUDENT LEARNING PROGRESS
# --------------------------------------------------

@router.get("/students/{student_id}/progress")
def retrieve_student_progress(
    student_id: str,
    limit: int = Query(default=100, ge=1, le=100),
):
    """
    Retrieve chronological quiz scores for a progress chart.
    """

    try:
        progress = get_student_progress(
            student_id=student_id,
            limit=limit,
        )

        return {
            "success": True,
            **progress,
        }

    except ValueError as e:
        raise HTTPException(
            status_code=422,
            detail=str(e),
        )

    except Exception as e:
        print(f"Student progress retrieval error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve student progress.",
        )
