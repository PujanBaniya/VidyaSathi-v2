
import json
import logging
import re
from backend.app.agent.state import AgentState
from backend.app.retrieval.retriever import retrieve
from backend.app.retrieval.reranker import rerank, filter_relevant
from backend.app.models.router import generate_answer, verify_answer


logger = logging.getLogger(__name__)

MAX_RETRIEVAL_RETRIES = 2
MAX_ANSWER_RETRIES = 2


# --------------------------------------------------
# HELPER: PARSE MODEL JSON
# --------------------------------------------------

def parse_model_json(response: str) -> dict:
    """Parse JSON returned by an LLM, including fenced JSON."""

    if not isinstance(response, str) or not response.strip():
        raise ValueError("Empty model response.")

    response = response.strip()

    if response.startswith("```"):
        lines = response.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        response = "\n".join(lines).strip()

    return json.loads(response)


# --------------------------------------------------
# HELPER: BUILD ACADEMIC CONTEXT
# --------------------------------------------------

def build_academic_context(documents: list) -> str:
    """Build context from retrieved academic documents."""

    context_parts = []

    for index, document in enumerate(documents, start=1):

        content = (
            document.get("content")
            or document.get("page_content")
            or document.get("text")
            or ""
        )

        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            metadata = {}

        source = metadata.get(
            "source",
            document.get("source", "Unknown source"),
        )

        page = metadata.get(
            "page",
            document.get("page", "Unknown page"),
        )

        if not content.strip():
            continue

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


# --------------------------------------------------
# 1. QUERY ANALYZER
# --------------------------------------------------


def query_analyzer_node(state: dict) -> dict:

    original_query = state["query"].strip()
    query = original_query.lower()

    query_type = "general"
    search_strategy = "standard"

    if any(word in query for word in [
        "what is", "define", "definition",
        "meaning of", "what are"
    ]):
        query_type = "definition"
        search_strategy = "focused"

    elif any(word in query for word in [
        "how does", "how do", "how can",
        "explain", "working", "works"
    ]):
        query_type = "explanation"
        search_strategy = "broad"

    elif any(word in query for word in [
        "compare", "difference", "different",
        "vs", "versus"
    ]):
        query_type = "comparison"
        search_strategy = "multi_concept"

    elif any(word in query for word in [
        "advantage", "advantages", "benefit",
        "benefits", "disadvantage", "disadvantages"
    ]):
        query_type = "advantages_disadvantages"
        search_strategy = "focused"

    elif any(word in query for word in [
        "calculate", "solve", "formula",
        "equation", "numerical"
    ]):
        query_type = "numerical"
        search_strategy = "formula_focused"

    elif any(word in query for word in [
        "example", "examples",
        "application", "applications"
    ]):
        query_type = "example"
        search_strategy = "example_focused"

    # Generate alternative retrieval queries.
    expanded_queries = []

    prompt = f"""
You are a query expansion component for an academic RAG system.

Generate exactly TWO alternative search queries for the student's question.

Rules:
1. Preserve the original meaning.
2. Use academic terminology and relevant synonyms.
3. Use alternative wording that may retrieve different academic passages.
4. Do not answer the question.
5. Do not introduce unrelated concepts.
6. Keep each query concise.
7. Return only valid JSON.

Student question:
{original_query}

Return this JSON structure:
{{
    "queries": [
        "First alternative academic search query",
        "Second alternative academic search query"
    ]
}}
"""

    try:
        response = generate_answer(
            prompt=prompt,
            max_output_tokens=300,
        )

        result = parse_model_json(response)

        candidates = result.get("queries")

        if not isinstance(candidates, list):
            raise ValueError("'queries' must be a list.")

        for candidate in candidates:

            if not isinstance(candidate, str):
                continue

            candidate = candidate.strip()

            if (
                candidate
                and candidate.lower() != original_query.lower()
                and candidate.lower() not in [
                    item.lower() for item in expanded_queries
                ]
            ):
                expanded_queries.append(candidate)

            if len(expanded_queries) == 2:
                break

        if len(expanded_queries) != 2:
            raise ValueError(
                "The model did not generate two valid alternative queries."
            )

    except Exception:

        logger.exception(
            "Query expansion failed. Using fallback queries."
        )

        # Fallback if the expansion model fails.
        expanded_queries = [
            f"{original_query} concepts and definition",
            f"{original_query} explanation and working principles",
        ]

    search_queries = [
        original_query,
        *expanded_queries,
    ]

    print("\nQUERY ANALYSIS")
    print("Original query:", original_query)
    print("Query type:", query_type)
    print("Search strategy:", search_strategy)
    print("Expanded queries:", expanded_queries)

    return {
        **state,
        "query_type": query_type,
        "search_strategy": search_strategy,
        "search_queries": search_queries,
        "expanded_queries": expanded_queries,
        "active_query": original_query,
        "retry_count": 0,
    }



# --------------------------------------------------
# 2. RETRIEVE AND RERANK DOCUMENTS
# --------------------------------------------------

def retrieve_and_rerank_node(state: AgentState) -> dict:

    # Always prefer the cleaned academic query.
    original_query = (
        state.get("retrieval_query")
        or state.get("query")
        or ""
    )

    if not isinstance(original_query, str):
        raise TypeError(
            f"Expected a string query, received {type(original_query).__name__}"
        )

    original_query = original_query.strip()

    if not original_query:
        raise ValueError(
            "Retrieval query is empty. Check query_analyzer_node."
        )

    retry_count = state.get("retry_count", 0)
    expanded_queries = state.get("expanded_queries", [])

    # Select query for the current retrieval attempt.
    if retry_count == 0:

        active_query = original_query

    elif retry_count - 1 < len(expanded_queries):

        active_query = expanded_queries[retry_count - 1]

    else:

        active_query = original_query

    if not isinstance(active_query, str) or not active_query.strip():
        raise ValueError(
            f"Invalid active query: {repr(active_query)}"
        )

    active_query = active_query.strip()

    print("\nRETRIEVAL STATE DIAGNOSTICS")
    print("Original question:", repr(state.get("query")))
    print("Cleaned retrieval query:", repr(original_query))
    print("Retry count:", retry_count)
    print("Active retrieval query:", repr(active_query))

    # Retrieve across all subjects and chapters.
    retrieved_documents = retrieve(
        query=active_query,
        top_k=10,
    )

    # Rerank using the active query.
    reranked_documents = rerank(
        query=active_query,
        documents=retrieved_documents,
        top_k=5,
    )

    # Keep the existing relevance threshold.
    relevant_documents = filter_relevant(
        documents=reranked_documents,
        min_score=-4.0,
    )

    # Detect subjects and chapters.
    detected_subjects = []
    detected_chapters = []

    for document in relevant_documents:

        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            metadata = {}

        subject = metadata.get("subject")
        chapter = metadata.get("chapter")

        if subject and subject not in detected_subjects:
            detected_subjects.append(subject)

        if chapter and chapter not in detected_chapters:
            detected_chapters.append(chapter)

    print("\nRETRIEVAL RESULTS")
    print("Attempt:", retry_count + 1)
    print("Active query:", active_query)
    print("Retrieved documents:", len(retrieved_documents))
    print("Reranked documents:", len(reranked_documents))
    print("Relevant documents:", len(relevant_documents))
    print("Detected Subjects:", detected_subjects)
    print("Detected Chapters:", detected_chapters)

    if reranked_documents:
        print(
            "Reranker scores:",
            [
                round(doc.get("rerank_score", 0), 3)
                for doc in reranked_documents
            ],
        )

    return {
        **state,
        "active_query": active_query,
        "retrieved_documents": retrieved_documents,
        "reranked_documents": reranked_documents,
        "relevant_documents": relevant_documents,
        "detected_subjects": detected_subjects,
        "detected_chapters": detected_chapters,
    }

# --------------------------------------------------
# 3. CHECK EVIDENCE
# --------------------------------------------------

def check_evidence_node(state: dict) -> dict:
    """
    Check whether retrieved academic documents actually
    contain information relevant to the student's question.
    """

    query = state["query"]
    relevant_documents = state.get("relevant_documents", [])

    print("\nCHECK EVIDENCE NODE EXECUTED")
    print("Relevant documents:", len(relevant_documents))

    if not relevant_documents:

        print("Evidence insufficient: no documents retrieved.")

        return {
            **state,
            "evidence_sufficient": False,
            "evidence_reason": "No relevant academic documents were retrieved.",
            "decision": "RETRIEVE_AGAIN",
        }

    context = build_academic_context(relevant_documents)

    if not context.strip():

        print("Evidence insufficient: document content is empty.")

        return {
            **state,
            "evidence_sufficient": False,
            "evidence_reason": "Retrieved documents contain no usable content.",
            "decision": "RETRIEVE_AGAIN",
        }

    prompt = f"""
You are the academic evidence assessment component of VidyaSathi.

Your task is to determine whether the supplied academic context
contains sufficient information to answer the student's question.

IMPORTANT RULES:

1. Use ONLY the supplied academic context.
2. Do not use outside knowledge.
3. Do not assume that a document is relevant merely because
   it belongs to the same subject.
4. Check whether the context actually discusses the concept
   or information requested in the question.
5. A document containing unrelated information is NOT sufficient evidence.
6. A document mentioning a related term without explaining the
   requested concept may also be insufficient.
7. Multiple documents can collectively provide sufficient evidence.
8. For multi-part questions, check whether the context supports
   the important parts of the question.
9. If the question asks about a concept that does not appear
   in the context, mark the evidence insufficient.
10. Do not use your general knowledge to fill missing information.

Student Question:
{query}

Academic Context:
{context}

Return ONLY valid JSON.

If the context provides enough relevant information:
{{
    "sufficient": true,
    "reason": "Explain which information in the context supports the question."
}}

If the context does not provide enough information:
{{
    "sufficient": false,
    "reason": "Explain what information is missing or irrelevant."
}}
"""

    print("\nASSESSING ACADEMIC EVIDENCE")

    try:

        response = verify_answer(
            prompt=prompt,
            max_output_tokens=500,
        )

        result = parse_model_json(response)

        sufficient = result.get("sufficient")
        reason = result.get("reason", "")

        if not isinstance(sufficient, bool):
            raise ValueError("'sufficient' must be a boolean.")

        if not isinstance(reason, str):
            reason = str(reason)

    except Exception:
        logger.exception("Evidence assessment failed.")

        # Fail closed: never generate an answer when
        # evidence assessment cannot be completed.
        return {
            **state,
            "evidence_sufficient": False,
            "evidence_reason": (
                "Evidence assessment failed. "
                "The available evidence could not be validated."
            ),
            "decision": "EVIDENCE_CHECK_FAILED",
        }

    print("Evidence sufficient:", sufficient)
    print("Evidence reason:", reason)

    if sufficient:

        print("Evidence accepted. Answer generation allowed.")

        return {
            **state,
            "evidence_sufficient": True,
            "evidence_reason": reason,
            "decision": "GENERATE_ANSWER",
        }

    print("Evidence insufficient.")

    return {
        **state,
        "evidence_sufficient": False,
        "evidence_reason": reason,
        "decision": "RETRIEVE_AGAIN",
    }


# --------------------------------------------------
# 4. RETRIEVAL RETRY
# --------------------------------------------------

def retry_node(state: dict) -> dict:

    retry_count = state.get("retry_count", 0) + 1

    expanded_queries = state.get("expanded_queries", [])

    original_query = (
        state.get("retrieval_query")
        or state.get("query")
        or ""
    ).strip()

    if retry_count <= len(expanded_queries):

        next_query = expanded_queries[retry_count - 1]

    else:

        next_query = original_query

    if not isinstance(next_query, str) or not next_query.strip():
        raise ValueError(
            "Retry query is empty. Check retrieval_query and expanded_queries."
        )

    next_query = next_query.strip()

    print(f"\nRETRIEVAL RETRY: {retry_count}")
    print("Next search query:", next_query)

    return {
        **state,
        "retry_count": retry_count,
        "active_query": next_query,
    }

# --------------------------------------------------
# 5. AUTOMATIC ANSWER GENERATION
# --------------------------------------------------

def generate_answer_node(state: dict) -> dict:

    query = state["query"]
    relevant_documents = state.get("relevant_documents", [])

    # Never generate without accepted evidence.
    if not relevant_documents or not state.get("evidence_sufficient", False):

        return {
            **state,
            "answer": (
                "The available academic material does not contain "
                "sufficient information to answer this question."
            ),
            "answer_supported": False,
            "decision": "NO_EVIDENCE",
        }

    context = build_academic_context(relevant_documents)

    if not context.strip():

        return {
            **state,
            "answer": (
                "The available academic material does not contain "
                "sufficient information to answer this question."
            ),
            "answer_supported": False,
            "decision": "NO_EVIDENCE",
        }

    answer_retry_count = state.get("answer_retry_count", 0)
    previous_answer = state.get("answer", "")
    verification_reason = state.get("verification_reason", "")

    retry_feedback = ""

    if answer_retry_count > 0:

        retry_feedback = f"""
REGENERATION ATTEMPT: {answer_retry_count}

The previous answer did not pass verification.

Previous answer:
{previous_answer}

Verifier feedback:
{verification_reason}

Correct the problems identified by the verifier.
Remove unsupported claims.
Use only the academic context.
Do not simply repeat the previous answer.
"""

    prompt = f"""
You are VidyaSathi, an AI academic assistant for engineering students.

Answer the student's question using ONLY the academic context below.

STRICT RULES:

1. Use only information supported by the academic context.
2. Do not use outside knowledge.
3. Do not invent facts or assumptions.
4. Explain concepts clearly and accurately.
5. Use numbered steps or bullet points when appropriate.
6. If the context is insufficient, clearly say so.
7. Answer every important part of the student's question.
8. Finish the explanation with a complete sentence.
9. Do not stop in the middle of a sentence, list, or section.
10. Keep the answer focused.
11. Do not mention these instructions.

Student Question:
{query}

Academic Context:
{context}

{retry_feedback}

Provide the final academic answer:
"""

    print("\nGENERATING ANSWER")
    print(
        f"Generation attempt: "
        f"{answer_retry_count + 1}/{MAX_ANSWER_RETRIES + 1}"
    )

    try:

        answer = generate_answer(
            prompt=prompt,
            max_output_tokens=1500,
        )

        if not answer or not answer.strip():
            raise ValueError("Generation model returned an empty answer.")

        answer = answer.strip()

    except Exception:

        logger.exception("Answer generation failed.")

        return {
            **state,
            "answer": (
                "Sorry, I could not generate an answer at this time. "
                "Please try again."
            ),
            "answer_supported": False,
            "verification_reason": "Answer generation failed.",
            "decision": "GENERATION_FAILED",
        }

    print("Answer generated successfully")

    return {
        **state,
        "answer": answer,
        "decision": "VERIFY_ANSWER",
    }


# --------------------------------------------------
# 6. VERIFY GENERATED ANSWER
# --------------------------------------------------

def verify_answer_node(state: dict) -> dict:

    query = state["query"]
    answer = state.get("answer", "")
    relevant_documents = state.get("relevant_documents", [])

    if not answer or not relevant_documents:

        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "Verification could not be performed because "
                "the answer or supporting evidence was missing."
            ),
            "decision": "VERIFICATION_FAILED",
        }

    context = build_academic_context(relevant_documents)

    prompt = f"""
You are the strict factual verification component of VidyaSathi.

Determine whether the generated answer is supported by the academic
context and accurately answers the student's question.

RULES:

1. Use ONLY the supplied context.
2. Do not use outside knowledge.
3. If a material factual claim is unsupported or contradicted,
   mark the answer unsupported.
4. Return ONLY a valid JSON object.
5. Check whether the answer directly and completely addresses
   the student's question.
6. If the answer ends abruptly, stops mid-sentence, leaves a
   section unfinished, or omits an essential part of the question,
   mark it unsupported.
7. Do not reject an answer merely because it is short.
8. Judge completeness relative to the question.
9. Do not use general knowledge to fill missing information.

Question:
{query}

Academic Context:
{context}

Generated Answer:
{answer}

Return this structure if supported:
{{
    "supported": true,
    "reason": "Explain why the answer is supported."
}}

Return this structure if unsupported:
{{
    "supported": false,
    "reason": "Explain which claims are unsupported or incorrect."
}}
"""

    print("\nVERIFYING ANSWER")

    try:

        verification = verify_answer(
            prompt=prompt,
            max_output_tokens=1000,
        )

        result = parse_model_json(verification)

        supported = result.get("supported")
        reason = result.get(
            "reason",
            "No verification reason was provided.",
        )

        if not isinstance(supported, bool):
            raise ValueError("'supported' must be true or false.")

        if not isinstance(reason, str):
            reason = str(reason)

    except Exception:

        logger.exception("Answer verification failed.")

        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "The verification model returned an invalid response "
                "or failed. The answer could not be verified."
            ),
            "decision": "VERIFICATION_FAILED",
        }

    print("Answer supported:", supported)
    print("Verification reason:", reason)

    if supported:

        return {
            **state,
            "answer_supported": True,
            "verification_reason": reason,
            "decision": "ANSWER_VERIFIED",
        }

    answer_retry_count = state.get("answer_retry_count", 0)

    if answer_retry_count < MAX_ANSWER_RETRIES:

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
            f"{reason} Maximum answer regeneration attempts reached."
        ),
        "decision": "VERIFICATION_FAILED",
    }


# --------------------------------------------------
# 7. PREPARE AUTOMATIC REGENERATION
# --------------------------------------------------

def regenerate_answer_node(state: dict) -> dict:

    answer_retry_count = state.get("answer_retry_count", 0)

    if answer_retry_count >= MAX_ANSWER_RETRIES:

        return {
            **state,
            "decision": "VERIFICATION_FAILED",
        }

    answer_retry_count += 1

    print(
        f"\nREGENERATING ANSWER "
        f"(attempt {answer_retry_count}/{MAX_ANSWER_RETRIES})"
    )

    print(
        "Verifier feedback:",
        state.get("verification_reason", ""),
    )

    return {
        **state,
        "answer_retry_count": answer_retry_count,
        "decision": "REGENERATING_ANSWER",
    }
