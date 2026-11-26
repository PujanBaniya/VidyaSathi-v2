
"""
Calculate and update student proficiency.
"""

def calculate_updated_proficiency(
    previous_score: float,
    quiz_score: float,
    learning_rate: float = 0.30,
) -> float:
    """
    Update proficiency using an exponential moving average.

    New proficiency =
        Previous proficiency * (1 - learning_rate)
        + Latest quiz score * learning_rate
    """

    if not 0 <= quiz_score <= 100:
        raise ValueError("Quiz score must be between 0 and 100.")

    if not 0 <= previous_score <= 100:
        raise ValueError("Previous proficiency must be between 0 and 100.")

    if not 0 < learning_rate <= 1:
        raise ValueError("Learning rate must be greater than 0 and at most 1.")

    updated_score = (
        previous_score * (1 - learning_rate)
        + quiz_score * learning_rate
    )

    return round(updated_score, 2)
