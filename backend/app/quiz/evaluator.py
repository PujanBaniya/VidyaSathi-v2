
from typing import Dict, List

from backend.app.quiz.models import QuestionFeedback


def evaluate_quiz(
    answer_key: List[dict],
    student_answers: Dict[str, str],
    quiz_id: str,
) -> dict:
    """
    Evaluate quiz answers.

    Missing or empty answers are counted as unanswered.
    They are never automatically assigned an option.
    """

    if not answer_key:
        raise ValueError("Answer key is empty.")

    if not isinstance(student_answers, dict):
        raise ValueError("Student answers must be a dictionary.")

    # Build question lookup.
    question_lookup = {
        question["question_id"]: question
        for question in answer_key
    }

    if len(question_lookup) != len(answer_key):
        raise ValueError("Duplicate question IDs found in answer key.")

    # Reject unknown question IDs.
    unknown_questions = set(student_answers) - set(question_lookup)

    if unknown_questions:
        raise ValueError(
            f"Unknown question IDs: {sorted(unknown_questions)}"
        )

    total_questions = len(answer_key)

    correct_answers = 0
    incorrect_answers = 0
    unanswered_questions = 0

    feedback = []

    for question in answer_key:

        question_id = question["question_id"]
        correct_option = question["correct_answer"]

        # Get the submitted answer.
        selected_option = student_answers.get(question_id)

        # Handle unanswered questions.
        if selected_option is None or (
            isinstance(selected_option, str)
            and not selected_option.strip()
        ):
            selected_option = None
            is_correct = False
            unanswered_questions += 1

        else:
            if not isinstance(selected_option, str):
                raise ValueError(
                    f"Invalid answer type for {question_id}."
                )

            selected_option = selected_option.strip().upper()

            if selected_option not in {"A", "B", "C", "D"}:
                raise ValueError(
                    f"Invalid answer for {question_id}."
                )

            if selected_option == correct_option:
                is_correct = True
                correct_answers += 1
            else:
                is_correct = False
                incorrect_answers += 1

        # Save feedback without inventing an answer.
        feedback.append(
            QuestionFeedback(
                question_id=question_id,
                selected_option=selected_option or "",
                correct_option=correct_option,
                is_correct=is_correct,
                explanation=question["explanation"],
            ).model_dump()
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
