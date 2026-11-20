
import json
import re
import uuid

from backend.app.retrieval.retriever import retrieve
from backend.app.models.router import generate_answer

from backend.app.quiz.models import GeneratedQuestion


def build_quiz_context(documents: list) -> str:
    """Build academic context from retrieved document chunks."""

    context_parts = []

    for index, document in enumerate(documents, start=1):
        content = document.get("content", "")
        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            metadata = {}

        source = metadata.get("source", "Unknown source")
        page = metadata.get("page", "Unknown page")

        if content.strip():
            context_parts.append(
                f"""
--- SOURCE {index} ---
Document: {source}
Page: {page}

Academic Content:
{content}
"""
            )

    return "\n".join(context_parts)


def build_quiz_prompt(
    topic: str,
    difficulty: str,
    num_questions: int,
    context: str,
) -> str:
    """Create a strict academic MCQ generation prompt."""

    return f"""
You are VidyaSathi, an academic quiz generator.

Generate exactly {num_questions} multiple-choice questions.

TOPIC:
{topic}

DIFFICULTY:
{difficulty}

STRICT RULES:

1. Use ONLY the supplied academic context.
2. Do not use outside knowledge.
3. Generate exactly {num_questions} questions.
4. Every question must have exactly four options: A, B, C, D.
5. Each question must have exactly one correct answer.
6. All options must be meaningful and relevant to the topic.
7. Avoid duplicate or repetitive questions.
8. The correct answer must be supported by the context.
9. Provide a short explanation for each correct answer.
10. Do not include questions whose answers cannot be established
    from the context.
11. Return ONLY valid JSON.
12. Do not use Markdown code fences.
13. Do not add introductory or concluding text.

Required JSON structure:

{{
    "questions": [
        {{
            "question": "Question text",
            "options": {{
                "A": "First option",
                "B": "Second option",
                "C": "Third option",
                "D": "Fourth option"
            }},
            "correct_answer": "A",
            "explanation": "Explanation supported by the context."
        }}
    ]
}}

ACADEMIC CONTEXT:

{context}

Generate the quiz now.
"""


def parse_quiz_response(response: str) -> list:
    """Parse JSON returned by the LLM."""

    if not response or not response.strip():
        raise ValueError("The model returned an empty quiz response.")

    response = response.strip()

    # Remove Markdown code fences if present.
    response = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response,
        flags=re.IGNORECASE,
    ).strip()

    # Extract JSON object if the model adds surrounding text.
    start = response.find("{")
    end = response.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError("No valid JSON object found in model response.")

    response = response[start:end + 1]

    try:
        data = json.loads(response)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid quiz JSON: {error}"
        ) from error

    if not isinstance(data, dict):
        raise ValueError("Quiz response must be a JSON object.")

    questions = data.get("questions")

    if not isinstance(questions, list):
        raise ValueError("'questions' must be a list.")

    return questions


def validate_questions(
    questions: list,
    expected_count: int,
) -> list:
    """Validate and convert generated questions into internal models."""

    if len(questions) != expected_count:
        raise ValueError(
            f"Expected {expected_count} questions, "
            f"but received {len(questions)}."
        )

    validated_questions = []

    for index, item in enumerate(questions, start=1):

        if not isinstance(item, dict):
            raise ValueError(
                f"Question {index} must be a JSON object."
            )

        question = item.get("question")
        options = item.get("options")
        correct_answer = item.get("correct_answer")
        explanation = item.get("explanation")

        if not isinstance(question, str) or not question.strip():
            raise ValueError(
                f"Question {index} has invalid question text."
            )

        if not isinstance(options, dict):
            raise ValueError(
                f"Question {index} has invalid options."
            )

        required_options = {"A", "B", "C", "D"}

        if set(options.keys()) != required_options:
            raise ValueError(
                f"Question {index} must contain exactly A, B, C, D."
            )

        for option_id, option_text in options.items():
            if not isinstance(option_text, str) or not option_text.strip():
                raise ValueError(
                    f"Question {index}, option {option_id} is empty."
                )

        if correct_answer not in required_options:
            raise ValueError(
                f"Question {index} has an invalid correct answer."
            )

        if not isinstance(explanation, str) or not explanation.strip():
            raise ValueError(
                f"Question {index} has no valid explanation."
            )

        validated_questions.append(
            GeneratedQuestion(
                question_id=f"Q{index}",
                question=question.strip(),
                options=options,
                correct_answer=correct_answer,
                explanation=explanation.strip(),
            )
        )

    return validated_questions


def generate_quiz(
    topic: str,
    num_questions: int = 5,
    difficulty: str = "medium",
) -> dict:
    """
    Retrieve academic material and generate a grounded MCQ quiz.

    Returns the quiz ID, public questions, and internal answer key.
    """

    topic = topic.strip()

    if not topic:
        raise ValueError("Quiz topic cannot be empty.")

    if not 1 <= num_questions <= 20:
        raise ValueError("Number of questions must be between 1 and 20.")

    if difficulty not in {"easy", "medium", "hard"}:
        raise ValueError("Invalid quiz difficulty.")

    print(f"\nGenerating quiz for topic: {topic}")

    # 1. Retrieve academic material.
    documents = retrieve(
        query=topic,
        top_k=10,
    )

    if not documents:
        raise ValueError(
            "No academic material was found for this topic."
        )

    # 2. Build context.
    context = build_quiz_context(documents)

    if not context.strip():
        raise ValueError(
            "Retrieved documents did not contain usable academic content."
        )

    # 3. Build generation prompt.
    prompt = build_quiz_prompt(
        topic=topic,
        difficulty=difficulty,
        num_questions=num_questions,
        context=context,
    )

    # 4. Generate questions through existing Gemini/Groq router.
    print("\nGenerating MCQs using the LLM router...")

    response = generate_answer(
        prompt=prompt,
        max_output_tokens=3000,
    )

    # 5. Parse and validate JSON.
    raw_questions = parse_quiz_response(response)

    validated_questions = validate_questions(
        questions=raw_questions,
        expected_count=num_questions,
    )

    # 6. Create a unique quiz ID.
    quiz_id = str(uuid.uuid4())

    # 7. Build student-facing questions without answer keys.
    public_questions = []

    for question in validated_questions:
        public_questions.append({
            "question_id": question.question_id,
            "question": question.question,
            "options": [
                {
                    "option_id": option_id,
                    "text": option_text,
                }
                for option_id, option_text in question.options.items()
            ],
        })

    print(
        f"\nQuiz generated successfully: "
        f"{len(validated_questions)} questions"
    )

    return {
        "quiz_id": quiz_id,
        "topic": topic,
        "difficulty": difficulty,
        "questions": public_questions,
        "answer_key": [
            question.model_dump()
            for question in validated_questions
        ],
    }
