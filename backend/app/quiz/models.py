
from typing import Dict, List, Literal, Optional

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator,
)


Difficulty = Literal["easy", "medium", "hard"]


class QuizGenerateRequest(BaseModel):
    student_id: str = Field(min_length=1, max_length=100)
    topic: str = Field(min_length=2, max_length=200)
    num_questions: int = Field(default=5, ge=1, le=20)
    difficulty: Optional[Difficulty] = None

    @field_validator("student_id", "topic")
    @classmethod
    def strip_text(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty.")

        return value


class QuizOption(BaseModel):
    option_id: Literal["A", "B", "C", "D"]
    text: str = Field(min_length=1)


class QuizQuestion(BaseModel):
    question_id: str
    question: str
    options: List[QuizOption]

    @model_validator(mode="after")
    def validate_options(self):
        option_ids = [option.option_id for option in self.options]

        if len(option_ids) != 4 or set(option_ids) != {"A", "B", "C", "D"}:
            raise ValueError("Each question must have options A, B, C and D.")

        return self


class QuizGenerateResponse(BaseModel):
    success: bool
    quiz_id: str
    topic: str
    difficulty: Difficulty
    questions: List[QuizQuestion]


class GeneratedQuestion(BaseModel):
    question_id: str
    question: str
    options: Dict[str, str]
    correct_answer: Literal["A", "B", "C", "D"]
    explanation: str

    @field_validator("question", "explanation")
    @classmethod
    def validate_nonempty(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty.")

        return value

    @model_validator(mode="after")
    def validate_answer_options(self):
        if set(self.options.keys()) != {"A", "B", "C", "D"}:
            raise ValueError("Answer key must contain options A, B, C and D.")

        return self


class QuizSubmissionRequest(BaseModel):
    quiz_id: str = Field(min_length=1)
    answers: Dict[str, str] = Field(default_factory=dict)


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


class StudentProfileResponse(BaseModel):
    student_id: str
    total_quizzes: int
    total_questions: int
    correct_answers: int
    proficiency_score: float
    current_difficulty: Difficulty
    last_topic: Optional[str] = None
    last_quiz_score: Optional[float] = None
