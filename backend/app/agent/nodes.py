
import json
import logging
import re

from backend.app.visual.visual_retriever import retrieve_visuals
from backend.app.agent.state import AgentState
from backend.app.retrieval.retriever import retrieve
from backend.app.retrieval.reranker import rerank, filter_relevant
from backend.app.models.router import generate_answer, verify_answer


logger = logging.getLogger(__name__)

MAX_RETRIEVAL_RETRIES = 2
MAX_ANSWER_RETRIES = 2


# ==================================================
# 1. JSON PARSING
# ==================================================

def parse_model_json(response: str) -> dict:
    """Safely parse JSON returned by an LLM."""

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

    result = json.loads(response)

    if not isinstance(result, dict):
        raise ValueError("Model response must be a JSON object.")

    return result


# ==================================================
# 2. VISUAL REQUEST DETECTION
# ==================================================

VISUAL_KEYWORDS = [
    "diagram",
    "figure",
    "image",
    "illustration",
    "illustrate",
    "flowchart",
    "chart",
    "graph",
    "visual",
    "visualize",
    "visualise",
    "picture",
    "sketch",
    "draw",
    "drawing",
]


def detect_visual_request(question: str) -> bool:
    """
    Detect explicit requests for academic visuals.
    """

    if not question:
        return False

    text = question.lower()

    pattern = (
        r"\b("
        + "|".join(re.escape(word) for word in VISUAL_KEYWORDS)
        + r")\b"
    )

    return bool(re.search(pattern, text))


# ==================================================
# 3. CLEAN VISUAL WORDS FROM RETRIEVAL QUERY
# ==================================================

def clean_retrieval_query(question: str) -> str:
    """
    Remove visual presentation instructions from the
    retrieval query while preserving the original question.

    Example:
        Explain OSI model with diagram
        ->
        Explain OSI model
    """

    if not question:
        return ""

    query = question.strip()

    visual_terms = "|".join(
        re.escape(word)
        for word in VISUAL_KEYWORDS
    )

    patterns = [
        rf"\bwith\s+(?:a\s+|an\s+|the\s+)?(?:{visual_terms})\b",
        rf"\b(?:show|draw|display|provide|include)\s+(?:me\s+)?(?:a\s+|an\s+|the\s+)?(?:{visual_terms})\b",
        rf"\b(?:{visual_terms})\b",
    ]

    for pattern in patterns:
        query = re.sub(
            pattern,
            " ",
            query,
            flags=re.IGNORECASE,
        )

    query = re.sub(r"\s+", " ", query).strip()
    query = re.sub(r"^[,;:\-]+|[,;:\-]+$", "", query).strip()

    # If the question consisted only of a visual request,
    # retain the original rather than producing an empty query.
    return query if query else question.strip()


# ==================================================
# 4. BUILD ACADEMIC CONTEXT
# ==================================================

def build_academic_context(documents: list) -> str:
    """
    Convert retrieved academic documents into a context string.
    """

    context_parts = []

    for index, document in enumerate(documents, start=1):

        if not isinstance(document, dict):
            continue

        content = (
            document.get("content")
            or document.get("page_content")
            or document.get("text")
            or ""
        )

        if not isinstance(content, str) or not content.strip():
            continue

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

        subject = metadata.get("subject", "Unknown subject")
        chapter = metadata.get("chapter", "Unknown chapter")

        context_parts.append(
            f"""
--- SOURCE {index} ---

Subject: {subject}
Chapter: {chapter}
Document: {source}
Page: {page}

Academic Content:
{content}
"""
        )

    return "\n".join(context_parts)


# ==================================================
# 5. QUERY ANALYZER
# ==================================================

def query_analyzer_node(state: dict) -> dict:

    original_query = state["query"].strip()

    # Detect visuals using the original question.
    visual_required = detect_visual_request(original_query)

    # Remove visual instructions for academic retrieval.
    retrieval_query = clean_retrieval_query(original_query)

    query = retrieval_query.lower()

    print("\nVISUAL REQUEST ANALYSIS")
    print("Visual required:", visual_required)

    print("\nRETRIEVAL QUERY CLEANING")
    print("Original query:", original_query)
    print("Retrieval query:", retrieval_query)

    # Classify the actual academic question.
    query_type = "general"
    search_strategy = "standard"

    if any(word in query for word in [
        "what is",
        "define",
        "definition",
        "meaning of",
        "what are",
    ]):
        query_type = "definition"
        search_strategy = "focused"

    elif any(word in query for word in [
        "how does",
        "how do",
        "how can",
        "explain",
        "working",
        "works",
    ]):
        query_type = "explanation"
        search_strategy = "broad"

    elif any(word in query for word in [
        "compare",
        "difference",
        "different",
        "vs",
        "versus",
    ]):
        query_type = "comparison"
        search_strategy = "multi_concept"

    elif any(word in query for word in [
        "advantage",
        "advantages",
        "benefit",
        "benefits",
        "disadvantage",
        "disadvantages",
    ]):
        query_type = "advantages_disadvantages"
        search_strategy = "focused"

    elif any(word in query for word in [
        "calculate",
        "solve",
        "formula",
        "equation",
        "numerical",
    ]):
        query_type = "numerical"
        search_strategy = "formula_focused"

    elif any(word in query for word in [
        "example",
        "examples",
        "application",
        "applications",
    ]):
        query_type = "example"
        search_strategy = "example_focused"

    # ----------------------------------------------
    # Query expansion
    # ----------------------------------------------

    expanded_queries = []

    prompt = f"""
You are a query expansion component for an academic RAG system.

Generate exactly TWO alternative academic search queries.

Rules:
1. Preserve the original academic meaning.
2. Use academic terminology and relevant synonyms.
3. Use alternative wording that may retrieve different passages.
4. Do not answer the question.
5. Do not introduce unrelated concepts.
6. Keep each query concise.
7. Do not include visual instructions such as "with diagram"
   unless they are essential to the academic concept.
8. Return only valid JSON.

Academic question:
{retrieval_query}

Return exactly this JSON structure:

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

            if not candidate:
                continue

            if candidate.lower() == retrieval_query.lower():
                continue

            if candidate.lower() in [
                item.lower() for item in expanded_queries
            ]:
                continue

            expanded_queries.append(candidate)

            if len(expanded_queries) == 2:
                break

        if len(expanded_queries) != 2:
            raise ValueError(
                "Could not generate two valid alternative queries."
            )

    except Exception:

        logger.exception(
            "Query expansion failed. Using fallback queries."
        )

        expanded_queries = [
            f"{retrieval_query} concepts and definition",
            f"{retrieval_query} explanation and working principles",
        ]

    print("\nQUERY ANALYSIS")
    print("Original query:", original_query)
    print("Retrieval query:", retrieval_query)
    print("Query type:", query_type)
    print("Search strategy:", search_strategy)
    print("Expanded queries:", expanded_queries)

    return {
        **state,
        "query_type": query_type,
        "search_strategy": search_strategy,
        "retrieval_query": retrieval_query,
        "search_queries": [
            retrieval_query,
            *expanded_queries,
        ],
        "expanded_queries": expanded_queries,
        "active_query": retrieval_query,
        "retry_count": 0,
        "visual_required": visual_required,
    }


# ==================================================
# 6. RETRIEVE AND RERANK DOCUMENTS
# ==================================================
def retrieve_and_rerank_node(state: AgentState) -> dict:
    """
    Retrieve academic documents using a validated query,
    dynamically select relevant subjects, rerank results,
    and filter irrelevant documents.
    """

    # ----------------------------------------------
    # 1. Validate the original retrieval query
    # ----------------------------------------------

    original_query = (
        state.get("retrieval_query")
        or state.get("query")
        or ""
    )

    if not isinstance(original_query, str):
        original_query = str(original_query or "")

    original_query = original_query.strip()

    if not original_query:
        raise ValueError(
            "Retrieval query is missing or empty. "
            "Check query_analyzer_node and AgentState."
        )

    retry_count = state.get("retry_count", 0)

    try:
        retry_count = int(retry_count or 0)
    except (TypeError, ValueError):
        retry_count = 0

    expanded_queries = state.get("expanded_queries") or []

    if not isinstance(expanded_queries, list):
        expanded_queries = []

    # ----------------------------------------------
    # 2. Select the query for this retrieval attempt
    # ----------------------------------------------

    if retry_count > 0 and retry_count <= len(expanded_queries):
        active_query = expanded_queries[retry_count - 1]
    else:
        active_query = original_query

    if not isinstance(active_query, str):
        active_query = original_query

    active_query = active_query.strip()

    if not active_query:
        active_query = original_query

    if not active_query:
        raise ValueError(
            "Active retrieval query is empty. "
            "Retrieval cannot continue."
        )

    print("\nRETRIEVAL QUERY VALIDATION")
    print("Original query:", repr(original_query))
    print("Retry count:", retry_count)
    print("Active retrieval query:", repr(active_query))

    # ----------------------------------------------
    # 3. Retrieval configuration
    # ----------------------------------------------

    SUBJECT_DISTANCE_MARGIN = 0.08
    MAX_SELECTED_SUBJECTS = 3

    GLOBAL_TOP_K = 10
    SUBJECT_TOP_K = 5

    # ----------------------------------------------
    # 4. Global retrieval
    # ----------------------------------------------

    global_documents = retrieve(
        query=active_query,
        top_k=GLOBAL_TOP_K,
    )

    if not isinstance(global_documents, list):
        global_documents = []

    print("\nGLOBAL RETRIEVAL")
    print("Documents:", len(global_documents))

    # ----------------------------------------------
    # 5. Group results by subject
    # ----------------------------------------------

    subject_statistics = {}

    for rank, document in enumerate(global_documents, start=1):

        if not isinstance(document, dict):
            continue

        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            continue

        subject = metadata.get("subject")

        if not subject:
            continue

        try:
            distance = float(document.get("distance"))
        except (TypeError, ValueError):
            continue

        if subject not in subject_statistics:
            subject_statistics[subject] = {
                "best_distance": distance,
                "best_rank": rank,
                "document_count": 0,
            }

        subject_statistics[subject]["document_count"] += 1

        if distance < subject_statistics[subject]["best_distance"]:
            subject_statistics[subject]["best_distance"] = distance
            subject_statistics[subject]["best_rank"] = rank

    # ----------------------------------------------
    # 6. Dynamically select relevant subjects
    # ----------------------------------------------

    sorted_subjects = sorted(
        subject_statistics.items(),
        key=lambda item: item[1]["best_distance"],
    )

    selected_subjects = []

    if sorted_subjects:

        best_distance = sorted_subjects[0][1]["best_distance"]

        for subject, statistics in sorted_subjects:

            distance_gap = (
                statistics["best_distance"] - best_distance
            )

            if distance_gap <= SUBJECT_DISTANCE_MARGIN:
                selected_subjects.append(subject)

            if len(selected_subjects) >= MAX_SELECTED_SUBJECTS:
                break

        if not selected_subjects:
            selected_subjects = [sorted_subjects[0][0]]

    print("\nSUBJECT SELECTION ANALYSIS")

    for subject, statistics in sorted_subjects:

        distance_gap = (
            statistics["best_distance"]
            - sorted_subjects[0][1]["best_distance"]
        )

        print(
            f"{subject}: "
            f"best_distance={statistics['best_distance']:.4f}, "
            f"best_rank={statistics['best_rank']}, "
            f"documents={statistics['document_count']}, "
            f"distance_gap={distance_gap:.4f}, "
            f"selected={subject in selected_subjects}"
        )

    print("\nSELECTED SUBJECTS")
    print(selected_subjects)

    # ----------------------------------------------
    # 7. Subject-aware retrieval
    # ----------------------------------------------

    combined_documents = list(global_documents)
    subject_documents_count = 0

    for subject in selected_subjects:

        print(f"\nSUBJECT-AWARE RETRIEVAL: {subject}")

        # Validate the query again before calling retrieve().
        subject_query = active_query.strip()

        if not subject_query:
            continue

        subject_documents = retrieve(
            query=subject_query,
            top_k=SUBJECT_TOP_K,
            subject=subject,
        )

        if not isinstance(subject_documents, list):
            continue

        subject_documents_count += len(subject_documents)
        combined_documents.extend(subject_documents)

    # ----------------------------------------------
    # 8. Deduplication
    # ----------------------------------------------

    unique_documents = []
    seen_documents = set()

    for document in combined_documents:

        if not isinstance(document, dict):
            continue

        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            metadata = {}

        content = (
            document.get("content")
            or document.get("page_content")
            or ""
        )

        document_key = (
            metadata.get("source_path")
            or metadata.get("source", ""),
            metadata.get("chapter", ""),
            metadata.get("page", ""),
            content,
        )

        if document_key not in seen_documents:
            seen_documents.add(document_key)
            unique_documents.append(document)

    # ----------------------------------------------
    # 9. Reranking
    # ----------------------------------------------

    reranked_documents = rerank(
        query=active_query,
        documents=unique_documents,
        top_k=5,
    )

    if not isinstance(reranked_documents, list):
        reranked_documents = []

    # ----------------------------------------------
    # 10. Relevance filtering
    # ----------------------------------------------

    relevant_documents = filter_relevant(
        documents=reranked_documents,
        min_score=-4.0,
    )

    if not isinstance(relevant_documents, list):
        relevant_documents = []

    # ----------------------------------------------
    # 11. Detect subjects and chapters
    # ----------------------------------------------

    detected_subjects = []
    detected_chapters = []

    for document in relevant_documents:

        if not isinstance(document, dict):
            continue

        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            continue

        subject = metadata.get("subject")
        chapter = metadata.get("chapter")

        if subject and subject not in detected_subjects:
            detected_subjects.append(subject)

        if chapter and chapter not in detected_chapters:
            detected_chapters.append(chapter)

    # ----------------------------------------------
    # 12. Diagnostic logging
    # ----------------------------------------------

    print("\nOPTIMIZED SUBJECT-AWARE RETRIEVAL RESULTS")

    print("Attempt:", retry_count + 1)
    print("Active query:", active_query)
    print("Global documents:", len(global_documents))
    print("Available subjects:", len(subject_statistics))
    print("Selected subjects:", selected_subjects)
    print("Subject-specific documents:", subject_documents_count)
    print("Combined unique documents:", len(unique_documents))
    print("Reranked documents:", len(reranked_documents))
    print("Relevant documents:", len(relevant_documents))
    print("Detected subjects:", detected_subjects)
    print("Detected chapters:", detected_chapters)

    if reranked_documents:
        print(
            "Reranker scores:",
            [
                round(doc.get("rerank_score", 0), 3)
                for doc in reranked_documents
                if isinstance(doc, dict)
            ],
        )

    return {
        **state,
        "active_query": active_query,
        "retry_count": retry_count,
        "retrieved_documents": unique_documents,
        "reranked_documents": reranked_documents,
        "relevant_documents": relevant_documents,
        "detected_subjects": detected_subjects,
        "detected_chapters": detected_chapters,
    }


# ==================================================
# 7. CHECK ACADEMIC TEXT EVIDENCE
# ==================================================

def check_evidence_node(state: dict) -> dict:
    """
    Assess textual academic evidence independently of
    requested PDF figures and diagrams.
    """

    query = (
        state.get("retrieval_query")
        or state.get("query", "")
    ).strip()

    relevant_documents = state.get("relevant_documents", [])

    visual_required = state.get("visual_required", False)

    print("\nCHECK EVIDENCE NODE EXECUTED")
    print("Academic question:", query)
    print("Relevant documents:", len(relevant_documents))
    print("Visual requested:", visual_required)

    if not relevant_documents:
        return {
            **state,
            "evidence_sufficient": False,
            "evidence_reason": "No relevant academic documents were retrieved.",
            "decision": "RETRIEVE_AGAIN",
        }

    context = build_academic_context(relevant_documents)

    if not context.strip():
        return {
            **state,
            "evidence_sufficient": False,
            "evidence_reason": "Retrieved documents contain no usable academic text.",
            "decision": "RETRIEVE_AGAIN",
        }

    print("\nACADEMIC EVIDENCE CONTEXT SUMMARY")

    for index, document in enumerate(relevant_documents, start=1):

        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            metadata = {}

        content = (
            document.get("content")
            or document.get("page_content")
            or ""
        )

        print(
            f"Source {index}: "
            f"{metadata.get('source', 'Unknown')}, "
            f"Page: {metadata.get('page', 'Unknown')}, "
            f"Characters: {len(content)}"
        )

    prompt = f"""
You are the academic text evidence evaluator of VidyaSathi.

TASK:
Determine whether the academic text below contains sufficient
information to answer the student's academic question.

IMPORTANT SYSTEM ARCHITECTURE:

VidyaSathi has two independent evidence components:

1. Text retrieval: retrieves academic passages from PDFs.
2. Visual retrieval: retrieves original figures and diagrams
   from PDFs separately.

You are responsible ONLY for component 1.

STRICT RULES:

1. Evaluate only the supplied academic text.
2. Never require an image or diagram to be present in the text.
3. Never reject textual evidence because a figure is missing.
4. Ignore visual presentation requirements when evaluating
   academic text sufficiency.
5. A figure reference or caption alone does not prove that
   the text contains a detailed explanation.
6. Multiple academic passages may collectively provide
   sufficient evidence.
7. Do not use external knowledge.
8. Do not invent missing information.
9. Evaluate the main academic concept requested.
10. If the question requests a broad explanation, determine
    whether the context supports a meaningful explanation.
11. If the question requests specific components or functions,
    check whether the context supports those components.
12. Be strict about factual evidence, but do not demand
    unnecessary information.

STUDENT'S ACADEMIC QUESTION:
{query}

ACADEMIC TEXT:
{context}

Return ONLY valid JSON:

{{
    "sufficient": true,
    "reason": "The academic text contains sufficient information to answer the question."
}}

OR

{{
    "sufficient": false,
    "reason": "The academic text does not contain sufficient information to answer the question."
}}
"""

    print("\nASSESSING TEXTUAL ACADEMIC EVIDENCE")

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

        return {
            **state,
            "evidence_sufficient": False,
            "evidence_reason": "Academic evidence assessment failed.",
            "decision": "EVIDENCE_CHECK_FAILED",
        }

    print("Evidence sufficient:", sufficient)
    print("Evidence reason:", reason)

    if sufficient:

        print("Academic text evidence accepted.")

        return {
            **state,
            "evidence_sufficient": True,
            "evidence_reason": reason,
            "decision": "GENERATE_ANSWER",
        }

    print("Academic text evidence insufficient.")

    return {
        **state,
        "evidence_sufficient": False,
        "evidence_reason": reason,
        "decision": "RETRIEVE_AGAIN",
    }

# ==================================================
# 8. RETRIEVAL RETRY
# ==================================================

def retry_node(state: dict) -> dict:

    retry_count = state.get("retry_count", 0) + 1

    expanded_queries = state.get("expanded_queries", [])

    if retry_count <= len(expanded_queries):

        next_query = expanded_queries[retry_count - 1]

    else:

        next_query = state.get(
            "retrieval_query",
            state.get("query", ""),
        )

    print(f"\nRETRIEVAL RETRY: {retry_count}")
    print("Next search query:", next_query)

    return {
        **state,
        "retry_count": retry_count,
        "active_query": next_query,
    }


# ==================================================
# 9. GENERATE ANSWER
# ==================================================
def generate_answer_node(state: dict) -> dict:

    query = state["query"]
    relevant_documents = state.get("relevant_documents", [])

    visual_required = state.get("visual_required", False)

    if (
        not relevant_documents
        or not state.get("evidence_sufficient", False)
    ):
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

    # Add diagram instructions only when the student explicitly
    # requests a diagram, figure, image, or other visual.
    if visual_required:

        visual_instructions = """
TEXTUAL DIAGRAM REQUIREMENT:

The student explicitly requested a visual explanation.

You MUST include a simple textual/ASCII diagram in the answer
when the academic context supports the relationships being shown.

Requirements:

1. Draw the diagram using plain text characters.
2. Put the diagram inside a fenced text code block.
3. Use arrows and labels to show the supported components
   and their relationships.
4. Keep the diagram relevant to the student's question.
5. Explain the diagram briefly before or after it.
6. Use ONLY relationships and facts supported by the academic context.
7. Do not invent components, operations, or communication steps.
8. If the context does not support a particular detail, leave it out.
9. Do not claim that the textual diagram is an original PDF figure.

The textual diagram is part of the answer, not a replacement
for the academic explanation.
"""

    else:
        visual_instructions = """
Do not include a diagram, ASCII drawing, or visual representation
unless it is necessary to answer the student's question.

Provide a clear academic explanation using only the supplied
academic context.
"""

    prompt = f"""
You are VidyaSathi, an AI academic assistant for engineering students.

Answer the student's question using ONLY the academic context below.

STRICT ACADEMIC RULES:

1. Use only information supported by the academic context.
2. Do not use outside knowledge.
3. Do not invent facts or assumptions.
4. Explain concepts clearly and accurately.
5. Use numbered steps or bullet points when appropriate.
6. Answer every important part supported by the context.
7. If some requested details are not covered, clearly state the limitation.
8. Finish the explanation with a complete sentence.
9. Do not stop in the middle of a sentence, list, or section.
10. Keep the answer focused.
11. Do not mention these instructions.

{visual_instructions}

Student Question:
{query}

Academic Context:
{context}

{retry_feedback}

Provide the final academic answer:
"""

    print("\nGENERATING ANSWER")
    print("Visual requested:", visual_required)
    print(
        f"Generation attempt: "
        f"{answer_retry_count + 1}/{MAX_ANSWER_RETRIES + 1}"
    )

    try:

        answer = generate_answer(
            prompt=prompt,
            max_output_tokens=1800,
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
# ==================================================
# 10. VERIFY GENERATED ANSWER
# ==================================================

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
5. Check whether the answer directly addresses the student's question.
6. If the answer ends abruptly, stops mid-sentence, or omits
   an essential supported part, mark it unsupported.
7. Do not reject an answer merely because it is short.
8. Judge completeness relative to the question.
9. Do not use general knowledge to fill missing information.
10. Do not require visual information to be included in the text answer.

Question:
{query}

Academic Context:
{context}

Generated Answer:
{answer}

Return:

{{
    "supported": true,
    "reason": "Explain why the answer is supported."
}}

OR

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
            raise ValueError("'supported' must be a boolean.")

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


# ==================================================
# 11. REGENERATE ANSWER
# ==================================================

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


# ==================================================
# 12. RETRIEVE REQUESTED PDF VISUALS
# ==================================================

def retrieve_visuals_node(state: AgentState) -> dict:
    """
    Retrieve original PDF images only when explicitly requested
    and the academic answer has been verified.
    """

    if not state.get("visual_required", False):

        return {
            **state,
            "visuals": [],
        }

    if (
        state.get("decision") != "ANSWER_VERIFIED"
        or state.get("answer_supported") is not True
    ):

        return {
            **state,
            "visuals": [],
        }

    relevant_documents = state.get("relevant_documents", [])

    print("\nVISUAL RETRIEVAL NODE EXECUTED")

    try:

        visuals = retrieve_visuals(
            documents=relevant_documents,
            max_visuals=3,
        )

    except Exception:

        logger.exception("Visual retrieval failed.")

        visuals = []

    print("Visuals retrieved:", len(visuals))

    return {
        **state,
        "visuals": visuals,
        "visual_type": "extracted_pdf_images",
    }
