
from typing import Dict, List, Literal

from pydantic import BaseModel, Field, field_validator


class QuizGenerateRequest(BaseModel):
    topic: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Academic topic for quiz generation",
    )
    num_questions: int = Field(default=5, ge=1, le=20)
    difficulty: Literal["easy", "medium", "hard"] = "medium"

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Topic must contain at least 2 characters.")
        return value


class QuizOption(BaseModel):
    option_id: Literal["A", "B", "C", "D"]
    text: str = Field(..., min_length=1)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Option text cannot be empty.")
        return value


class QuizQuestion(BaseModel):
    question_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    options: List[QuizOption] = Field(
        ...,
        min_length=4,
        max_length=4,
    )

    @field_validator("options")
    @classmethod
    def validate_options(cls, value):
        option_ids = [option.option_id for option in value]

        if len(set(option_ids)) != 4:
            raise ValueError("Each question must have four unique options.")

        if set(option_ids) != {"A", "B", "C", "D"}:
            raise ValueError("Options must contain A, B, C and D.")

        return value


class QuizGenerateResponse(BaseModel):
    success: bool
    quiz_id: str
    topic: str
    difficulty: str
    questions: List[QuizQuestion]


class GeneratedQuestion(BaseModel):
    question_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    options: Dict[str, str]
    correct_answer: Literal["A", "B", "C", "D"]
    explanation: str = Field(..., min_length=1)

    @field_validator("question", "explanation")
    @classmethod
    def validate_required_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Question and explanation cannot be empty.")
        return value

    @field_validator("options")
    @classmethod
    def validate_answer_options(cls, value):
        required_options = {"A", "B", "C", "D"}

        if not isinstance(value, dict):
            raise ValueError("Options must be a dictionary.")

        if set(value.keys()) != required_options:
            raise ValueError("Options must contain exactly A, B, C and D.")

        cleaned_options = {}

        for key, text in value.items():
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"Option {key} cannot be empty.")

            cleaned_options[key] = text.strip()

        return cleaned_options


class QuizSubmissionRequest(BaseModel):
    quiz_id: str = Field(..., min_length=1)
    answers: Dict[str, Literal["A", "B", "C", "D"]]

    @field_validator("quiz_id")
    @classmethod
    def validate_quiz_id(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Quiz ID cannot be empty.")
        return value


class QuestionFeedback(BaseModel):
    question_id: str
    selected_option: str
    correct_option: str
    is_correct: bool
    explanation: str


class QuizResultResponse(BaseModel):
    success: bool
    quiz_id: str
    total_questions: int
    correct_answers: int
    incorrect_answers: int
    unanswered_questions: int
    score_percentage: float
    feedback: List[QuestionFeedback]
