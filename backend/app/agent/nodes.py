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

Determine whether the generated answer is supported by the
academic context.

Question:
{query}

Academic Context:
{context}

Generated Answer:
{answer}

Reply with exactly TWO lines.

First line must be exactly:
SUPPORTED: YES

or:
SUPPORTED: NO

Second line must start with:
REASON:

Example:

SUPPORTED: YES
REASON: The answer is supported by the provided academic context.

Do not use outside knowledge.
"""

    try:

        verification = generate_text(
            prompt=prompt,
            max_output_tokens=100,
        )

    except Exception as e:

        print("\n Verification model error:")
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

    if not verification or not verification.strip():

        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "Answer verification could not be completed "
                "because the verification model returned no response."
            ),
            "decision": "VERIFICATION_FAILED",
        }

    verification = verification.strip()

    verification_upper = verification.upper()

    if "SUPPORTED: YES" in verification_upper:

        reason = verification

        if "REASON:" in verification_upper:

            reason_start = verification_upper.index(
                "REASON:"
            )

            reason = verification[
                reason_start + len("REASON:"):
            ].strip()

        return {
            **state,
            "answer_supported": True,
            "verification_reason": reason,
            "decision": "ANSWER_VERIFIED",
        }

    if "SUPPORTED: NO" in verification_upper:

        reason = verification

        if "REASON:" in verification_upper:

            reason_start = verification_upper.index(
                "REASON:"
            )

            reason = verification[
                reason_start + len("REASON:"):
            ].strip()

        return {
            **state,
            "answer_supported": False,
            "verification_reason": reason,
            "decision": "REGENERATE_ANSWER",
        }

    return {
        **state,
        "answer_supported": False,
        "verification_reason": (
            "Answer verification returned an invalid format."
        ),
        "decision": "VERIFICATION_FAILED",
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