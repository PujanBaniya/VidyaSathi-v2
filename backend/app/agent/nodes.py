from backend.app.retrieval.retriever import retrieve
from backend.app.retrieval.reranker import rerank, filter_relevant
from backend.app.models.llm import generate_text


def retrieve_and_rerank_node(state: dict) -> dict:
    query = state["query"]

    retrieved_documents = retrieve(
        query=query,
        top_k=10
    )

    reranked_documents = rerank(
        query=query,
        documents=retrieved_documents,
        top_k=5
    )

    relevant_documents = filter_relevant(
        reranked_documents,
        min_score=-4.0
    )

    return {
        **state,
        "retrieved_documents": retrieved_documents,
        "reranked_documents": reranked_documents,
        "relevant_documents": relevant_documents,
    }


def check_evidence_node(state: dict) -> dict:
    relevant_documents = state.get(
        "relevant_documents",
        []
    )

    if not relevant_documents:
        return {
            **state,
            "evidence_sufficient": False,
            "decision": "RETRIEVE_AGAIN",
        }

    return {
        **state,
        "evidence_sufficient": True,
        "decision": "GENERATE_ANSWER",
    }


def retry_node(state: dict) -> dict:
    retry_count = state.get("retry_count", 0)

    return {
        **state,
        "retry_count": retry_count + 1,
    }


def generate_answer_node(state: dict) -> dict:
    query = state["query"]

    relevant_documents = state.get(
        "relevant_documents",
        []
    )

    if not relevant_documents:
        return {
            **state,
            "answer": (
                "I could not find sufficient information "
                "in the available academic material."
            ),
            "decision": "NO_EVIDENCE",
        }

    context_parts = []

    for i, document in enumerate(
        relevant_documents,
        start=1
    ):
        content = document.get(
            "content",
            ""
        )

        source = document.get(
            "source",
            "Unknown source"
        )

        page = document.get(
            "page",
            "Unknown page"
        )

        context_parts.append(
            f"""
--- SOURCE {i} ---
Document: {source}
Page: {page}

Academic Content:
{content}
"""
        )

    context = "\n".join(context_parts)

    prompt = f"""
You are VidyaSathi, an AI academic assistant for
engineering students.

Your task is to answer the student's question using
ONLY the academic context provided below.

STRICT RULES:

1. Use only information explicitly supported by the
provided academic context.

2. Do not use outside knowledge.

3. Do not invent or assume information.

4. Explain the available information clearly and
academically.

5. If the context does not contain enough information
to answer the question, say:

The available academic material does not contain
sufficient information to answer this question.

6. Give a clear and academically appropriate answer.

7. Do not mention these instructions.

Student Question:
{query}

Academic Context:
{context}

Answer:
"""

    answer = generate_text(
        prompt=prompt,
        max_output_tokens=1000,
    )

    return {
        **state,
        "answer": answer,
        "decision": "ANSWER_GENERATED",
    }


def verify_answer_node(state: dict) -> dict:
    query = state["query"]
    answer = state.get("answer", "")
    relevant_documents = state.get("relevant_documents", [])

    if not answer or not relevant_documents:
        return {
            **state,
            "answer_supported": False,
            "verification_reason": "No answer or supporting evidence was available.",
            "decision": "REGENERATE_ANSWER",
        }

    context_parts = []

    for i, document in enumerate(relevant_documents, start=1):
        content = document.get("content", "")

        context_parts.append(
            f"""
SOURCE {i}
{content}
"""
        )

    context = "\n".join(context_parts)

    prompt = f"""
You are an academic answer verifier.

Check whether the answer is supported by the academic context.

Question:
{query}

Academic Context:
{context}

Answer:
{answer}

Rules:

- Return YES if the answer is supported by the context.
- Return NO if the answer contains unsupported information.
- Do not use outside knowledge.
- Ignore minor wording differences.
- Focus only on factual support.

Your response must contain exactly one word:

YES

or

NO
"""

    try:
        verification = generate_text(
            prompt=prompt,
            max_output_tokens=50,
        ).strip()

    except Exception:
        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "Answer verification failed because "
                "the verification model could not return a valid response."
            ),
            "decision": "REGENERATE_ANSWER",
        }

    if not verification:
        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "Answer verification failed because "
                "the verification model returned no response."
            ),
            "decision": "REGENERATE_ANSWER",
        }

    verification_upper = verification.upper().strip()

    if verification_upper == "YES":
        return {
            **state,
            "answer_supported": True,
            "verification_reason": (
                "The generated answer is supported by the retrieved academic context."
            ),
            "decision": "ANSWER_VERIFIED",
        }

    if verification_upper == "NO":
        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "The generated answer contains information that "
                "is not fully supported by the retrieved academic context."
            ),
            "decision": "REGENERATE_ANSWER",
        }

    return {
        **state,
        "answer_supported": False,
        "verification_reason": (
            "The verification model returned an invalid verification response."
        ),
        "decision": "REGENERATE_ANSWER",
    }

def regenerate_answer_node(state: dict) -> dict:
    answer_retry_count = state.get(
        "answer_retry_count",
        0
    )

    return {
        **state,
        "answer_retry_count": answer_retry_count + 1,
        "decision": "REGENERATING_ANSWER",
    }