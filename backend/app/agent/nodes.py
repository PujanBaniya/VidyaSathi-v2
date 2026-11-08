import json

from backend.app.retrieval.retriever import retrieve
from backend.app.retrieval.reranker import rerank, filter_relevant
from backend.app.models.router import generate_answer, verify_answer


MAX_RETRIEVAL_RETRIES = 2
MAX_ANSWER_RETRIES = 2


# --------------------------------------------------
# 1. QUERY ANALYZER
# --------------------------------------------------

def query_analyzer_node(state: dict) -> dict:
    original_query = state["query"]
    query = original_query.strip().lower()

    query_type = "general"
    search_strategy = "standard"
    search_queries = [original_query]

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

    return {
        **state,
        "query_type": query_type,
        "search_strategy": search_strategy,
        "search_queries": search_queries,
    }


# --------------------------------------------------
# 2. RETRIEVE AND RERANK DOCUMENTS
# --------------------------------------------------

def retrieve_and_rerank_node(state: dict) -> dict:
    query = state["query"]

    retrieved_documents = retrieve(
        query=query,
        top_k=10,
    )

    reranked_documents = rerank(
        query=query,
        documents=retrieved_documents,
        top_k=5,
    )

    relevant_documents = filter_relevant(
        # reranked_documents,
        # min_score=-4.0,
        documents=reranked_documents,
        min_score=-4.0,
    )
    print("\nRERANKER SCORES")

    for index, document in enumerate(reranked_documents, start=1):
        print(f"\nDocument {index}")
        print("Score:", document.get("rerank_score"))
        print("Content:", document.get("content", "")[:200])

    print("\nRETRIEVAL RESULTS")
    print("Retrieved:", len(retrieved_documents))
    print("Reranked:", len(reranked_documents))
    print("Relevant:", len(relevant_documents))

    return {
        **state,
        "retrieved_documents": retrieved_documents,
        "reranked_documents": reranked_documents,
        "relevant_documents": relevant_documents,
    }


# --------------------------------------------------
# 3. CHECK EVIDENCE
# --------------------------------------------------

def check_evidence_node(state: dict) -> dict:
    relevant_documents = state.get("relevant_documents", [])

    print("\nCHECK EVIDENCE NODE EXECUTED")
    print("Relevant documents:", len(relevant_documents))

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


# --------------------------------------------------
# 4. RETRIEVAL RETRY
# --------------------------------------------------

def retry_node(state: dict) -> dict:
    retry_count = state.get("retry_count", 0) + 1

    print(f"\nRetrieval retry: {retry_count}")

    return {
        **state,
        "retry_count": retry_count,
    }


# --------------------------------------------------
# 5. AUTOMATIC ANSWER GENERATION
# --------------------------------------------------

def generate_answer_node(state: dict) -> dict:
    query = state["query"]
    relevant_documents = state.get("relevant_documents", [])

    if not relevant_documents:
        return {
            **state,
            "answer": (
                "The available academic material does not contain "
                "sufficient information to answer this question."
            ),
            "answer_supported": False,
            "decision": "NO_EVIDENCE",
        }

    context_parts = []

    for index, document in enumerate(relevant_documents, start=1):
        content = document.get("content", "")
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

        context_parts.append(
            f"""
--- SOURCE {index} ---
Document: {source}
Page: {page}

Academic Content:
{content}
"""
        )

    context = "\n".join(context_parts)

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
Remove unsupported claims. Use only the academic context.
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
10. Keep the answer focused; do not add unnecessary sections.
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

    except Exception as error:
        print("Answer generation failed:", error)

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

    context = "\n\n".join(
        f"--- SOURCE {index} ---\n{document.get('content', '')}"
        for index, document in enumerate(relevant_documents, start=1)
    )

    prompt = f"""
You are the strict factual verification component of VidyaSathi.

Determine whether the generated answer is supported by the academic
context and accurately answers the student's question.

Rules:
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
7. Do not reject an answer merely because it is short. Judge
   completeness relative to the question.
8. Do not return Markdown or text outside the JSON.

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

        verification = verification.strip()

    except Exception as error:
        print("Verification model error:", error)

        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "The verification model failed. "
                "The answer could not be verified."
            ),
            "decision": "VERIFICATION_FAILED",
        }

    if not verification:
        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "The verification model returned an empty response."
            ),
            "decision": "VERIFICATION_FAILED",
        }

    # Remove Markdown code fences if returned by the model.
    if verification.startswith("```"):
        lines = verification.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        verification = "\n".join(lines).strip()

    try:
        result = json.loads(verification)

        supported = result.get("supported")
        reason = result.get(
            "reason",
            "No verification reason was provided.",
        )

        if not isinstance(supported, bool):
            raise ValueError("'supported' must be true or false")

        if not isinstance(reason, str):
            reason = str(reason)

    except (json.JSONDecodeError, ValueError, AttributeError) as error:
        print("Invalid verification response:", verification)
        print("Parsing error:", error)

        return {
            **state,
            "answer_supported": False,
            "verification_reason": (
                "The verification model returned an invalid response. "
                "The answer could not be verified."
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
