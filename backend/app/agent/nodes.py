from backend.app.retrieval.retriever import retrieve
from backend.app.retrieval.reranker import rerank, filter_relevant
from backend.app.models.router import(
    generate_answer,
    verify_answer,
)
import json

from backend.app.agent.prompts import (
    ANSWER_VERIFICATION_PROMPT,
)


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

def query_analyzer_node(state: dict) -> dict:
    query = state["query"].strip().lower()

    query_type = "general"
    search_strategy = "standard"
    search_queries = [state["query"]]

    if any(
        word in query
        for word in [
            "what is",
            "define",
            "definition",
            "meaning of",
            "what are",
        ]
    ):
        query_type = "definition"
        search_strategy = "focused"

    elif any(
        word in query
        for word in [
            "how does",
            "how do",
            "how can",
            "explain",
            "working",
            "works",
        ]
    ):
        query_type = "explanation"
        search_strategy = "broad"

    elif any(
        word in query
        for word in [
            "compare",
            "difference",
            "different",
            "vs",
            "versus",
        ]
    ):
        query_type = "comparison"
        search_strategy = "multi_concept"

    elif any(
        word in query
        for word in [
            "advantage",
            "advantages",
            "benefit",
            "benefits",
            "disadvantage",
            "disadvantages",
        ]
    ):
        query_type = "advantages_disadvantages"
        search_strategy = "focused"

    elif any(
        word in query
        for word in [
            "calculate",
            "solve",
            "formula",
            "equation",
            "numerical",
        ]
    ):
        query_type = "numerical"
        search_strategy = "formula_focused"

    elif any(
        word in query
        for word in [
            "example",
            "examples",
            "application",
            "applications",
        ]
    ):
        query_type = "example"
        search_strategy = "example_focused"

    return {
        **state,
        "query_type": query_type,
        "search_strategy": search_strategy,
        "search_queries": search_queries,
    }

# def check_evidence_node(state: dict) -> dict:
#     relevant_documents = state.get(
#         "relevant_documents",
#         []
#     )

#     if not relevant_documents:
#         return {
#             **state,
#             "evidence_sufficient": False,
#             "decision": "RETRIEVE_AGAIN",
#         }

#     return {
#         **state,
#         "evidence_sufficient": True,
#         "decision": "GENERATE_ANSWER",
#     }

def check_evidence_node(state: dict) -> dict:

    print("\nCHECK EVIDENCE NODE EXECUTED")

    relevant_documents = state.get(
        "relevant_documents",
        []
    )

    print(
        "Relevant documents inside check:",
        len(relevant_documents)
    )

    if not relevant_documents:
        print("Evidence insufficient")

        return {
            **state,
            "evidence_sufficient": False,
            "decision": "RETRIEVE_AGAIN",
        }

    print("Evidence sufficient")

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

    answer = generate_answer(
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
    relevant_documents = state.get(
        "relevant_documents",
        []
    )

    if not answer or not relevant_documents:
        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "Answer verification could not be performed "
                "because the answer or supporting evidence was missing."
            ),
            "decision": "VERIFICATION_FAILED",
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

        context_parts.append(
            f"""
SOURCE {i}

{content}
"""
        )

    context = "\n".join(context_parts)

    prompt = f"""
You are the answer verification component of VidyaSathi.

Determine whether the generated answer is completely supported
by the academic context.

Rules:

1. Use ONLY the provided academic context.
2. Do NOT use outside knowledge.
3. Return ONLY valid JSON.
4. Do NOT return markdown.
5. Do NOT explain anything outside the JSON.

Question:
{query}

Academic Context:
{context}

Generated Answer:
{answer}

Return exactly one JSON object.

Example if supported:

{{
    "supported": true,
    "reason": "The generated answer is fully supported by the academic context."
}}

Example if unsupported:

{{
    "supported": false,
    "reason": "The generated answer contains information not supported by the academic context."
}}
"""

    try:

        verification = verify_answer(
            prompt=prompt,
            max_output_tokens=200,
        ).strip()

    except Exception as e:

        print("\nVerification model error:")
        print(e)

        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "Answer verification could not be completed "
                "because the verification model failed."
            ),
            "decision": "VERIFICATION_FAILED",
        }

    if not verification:

        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "Answer verification could not be completed "
                "because the verification model returned no response."
            ),
            "decision": "VERIFICATION_FAILED",
        }

    try:

        result = json.loads(verification)

        supported = result.get(
            "supported",
            False
        )

        reason = result.get(
            "reason",
            "No reason provided."
        )

    except Exception:

        print("\nInvalid verification response:")
        print(verification)

        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "Verification model returned invalid JSON."
            ),
            "decision": "VERIFICATION_FAILED",
        }

    if supported:

        return {
            **state,
            "answer_supported": True,
            "verification_reason": reason,
            "decision": "ANSWER_VERIFIED",
        }

    return {
        **state,
        "answer_supported": False,
        "verification_reason": reason,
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