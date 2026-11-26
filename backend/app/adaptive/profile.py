
"""
Student learning profile management.
"""

from backend.app.adaptive.proficiency import (
    calculate_updated_proficiency,
)

from backend.app.adaptive.difficulty import (
    recommend_difficulty,
)

from backend.app.quiz.storage import (
    create_student,
    get_student,
    update_student,
)


def get_or_create_student_profile(student_id: str) -> dict:
    """
    Retrieve an existing student profile.
    Create one if it does not exist.
    """

    if not student_id or not student_id.strip():
        raise ValueError("Student ID cannot be empty.")

    student_id = student_id.strip()

    profile = get_student(student_id)

    if profile is None:
        create_student(student_id)
        profile = get_student(student_id)

    return profile


def update_student_learning_profile(
    student_id: str,
    quiz_result: dict,
    topic: str,
) -> dict:
    """
    Update a student's learning profile after a successful quiz.
    """

    profile = get_or_create_student_profile(student_id)

    quiz_score = float(quiz_result["score_percentage"])

    previous_proficiency = float(
        profile["proficiency_score"]
    )

    # Calculate new proficiency.
    new_proficiency = calculate_updated_proficiency(
        previous_score=previous_proficiency,
        quiz_score=quiz_score,
    )

    # Recommend the next difficulty.
    next_difficulty = recommend_difficulty(
        new_proficiency
    )

    total_quizzes = profile["total_quizzes"] + 1

    total_questions = (
        profile["total_questions"]
        + quiz_result["total_questions"]
    )

    correct_answers = (
        profile["correct_answers"]
        + quiz_result["correct_answers"]
    )

    updated_profile = {
        "student_id": student_id,
        "total_quizzes": total_quizzes,
        "total_questions": total_questions,
        "correct_answers": correct_answers,
        "proficiency_score": new_proficiency,
        "current_difficulty": next_difficulty,
        "last_topic": topic,
        "last_quiz_score": quiz_score,
    }

    update_student(student_id, updated_profile)

    return get_student(student_id)
