
"""
Determine the next quiz difficulty from student proficiency.
"""

from typing import Literal

Difficulty = Literal["easy", "medium", "hard"]


def recommend_difficulty(proficiency_score: float) -> Difficulty:
    """
    Recommend difficulty based on proficiency.

    Below 40: Easy
    40 to below 75: Medium
    75 and above: Hard
    """

    score = max(0.0, min(100.0, float(proficiency_score)))

    if score < 40:
        return "easy"

    if score < 75:
        return "medium"

    return "hard"
