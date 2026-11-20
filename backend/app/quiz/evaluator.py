
from typing import Dict, List

from backend.app.quiz.models import QuestionFeedback


def evaluate_quiz(
    answer_key: List[dict],
    student_answers: Dict[str, str],
    quiz_id: str,
) -> dict:
    """
    Evaluate a student's quiz submission.

    Args:
        answer_key: Internally stored generated questions.
        student_answers: Dictionary such as {"Q1": "A", "Q2": "C"}.
        quiz_id: Unique quiz identifier.

    Returns:
        Quiz evaluation result with score and question feedback.
    """

    if not answer_key:
        raise ValueError("Answer key is empty.")

    if not isinstance(student_answers, dict):
        raise ValueError("Student answers must be a dictionary.")

    # Build lookup of valid question IDs.
    question_lookup = {
        question["question_id"]: question
        for question in answer_key
    }

    if len(question_lookup) != len(answer_key):
        raise ValueError("Duplicate question IDs found in answer key.")

    # Reject answers for questions that do not belong to this quiz.
    unknown_questions = set(student_answers) - set(question_lookup)

    if unknown_questions:
        raise ValueError(
            f"Unknown question IDs: {sorted(unknown_questions)}"
        )

    total_questions = len(answer_key)
    correct_answers = 0
    feedback = []

    for question in answer_key:
        question_id = question["question_id"]
        correct_option = question["correct_answer"]

        selected_option = student_answers.get(question_id)

        # No submitted answer.
        if selected_option is None:
            is_correct = False
            selected_option = ""

        else:
            selected_option = selected_option.strip().upper()

            if selected_option not in {"A", "B", "C", "D"}:
                raise ValueError(
                    f"Invalid answer for {question_id}."
                )

            is_correct = selected_option == correct_option

        if is_correct:
            correct_answers += 1

        feedback.append(
            QuestionFeedback(
                question_id=question_id,
                selected_option=selected_option,
                correct_option=correct_option,
                is_correct=is_correct,
                explanation=question["explanation"],
            ).model_dump()
        )

    incorrect_answers = sum(
        1 for item in feedback
        if item["selected_option"] and not item["is_correct"]
    )

    unanswered_questions = sum(
        1 for item in feedback
        if not item["selected_option"]
    )

    score_percentage = round(
        (correct_answers / total_questions) * 100,
        2,
    )

    return {
        "success": True,
        "quiz_id": quiz_id,
        "total_questions": total_questions,
        "correct_answers": correct_answers,
        "incorrect_answers": incorrect_answers,
        "unanswered_questions": unanswered_questions,
        "score_percentage": score_percentage,
        "feedback": feedback,
    }
