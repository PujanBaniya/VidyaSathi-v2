
import logging
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.agent.graph import build_agent_graph

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["Chat"],
)


# Build the LangGraph agent once and reuse it.
@lru_cache(maxsize=1)
def get_agent():
    return build_agent_graph()


# -----------------------------
# REQUEST MODEL
# -----------------------------

class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="The student's academic question",
    )


# -----------------------------
# RESPONSE MODELS
# -----------------------------

class SourceResponse(BaseModel):
    document: str
    page: Any = None
    excerpt: str = ""


class ChatResponse(BaseModel):
    success: bool
    status: str
    question: str
    answer: str
    verified: bool
    decision: str
    verification_reason: str
    sources: list[SourceResponse]


# -----------------------------
# DOCUMENT FIELD HELPERS
# -----------------------------

def get_document_fields(document):
    """Extract metadata and content from documents or dictionaries."""

    if isinstance(document, dict):
        metadata = document.get("metadata") or {}

        content = (
            document.get("page_content")
            or document.get("content")
            or document.get("text")
            or ""
        )
    else:
        metadata = getattr(document, "metadata", {}) or {}

        content = (
            getattr(document, "page_content", None)
            or getattr(document, "content", None)
            or getattr(document, "text", None)
            or ""
        )

    if not isinstance(metadata, dict):
        metadata = {}

    return metadata, str(content)


# -----------------------------
# SOURCE EXTRACTION
# -----------------------------

def extract_sources(documents: list) -> list[SourceResponse]:
    """Convert retrieved documents into API-friendly sources."""

    sources = []
    seen = set()

    for document in documents or []:

        metadata, content = get_document_fields(document)

        document_name = (
            metadata.get("source")
            or metadata.get("file_name")
            or metadata.get("filename")
            or metadata.get("document")
            or metadata.get("title")
            or metadata.get("path")
            or "Unknown document"
        )

        page = (
            metadata.get("page")
            if metadata.get("page") is not None
            else metadata.get("page_number")
        )

        source_key = (str(document_name), str(page))

        if source_key in seen:
            continue

        seen.add(source_key)

        if document_name == "Unknown document" and not content:
            continue

        sources.append(
            SourceResponse(
                document=str(document_name),
                page=page,
                excerpt=content[:500],
            )
        )

    return sources


# -----------------------------
# RESPONSE STATUS HANDLING
# -----------------------------

def get_response_status(decision: str, verified: bool) -> str:
    """Convert agent decisions into clear API statuses."""

    if decision == "ANSWER_VERIFIED" and verified:
        return "ANSWER_VERIFIED"

    if decision == "GENERATION_FAILED":
        return "GENERATION_FAILED"

    if decision == "VERIFICATION_FAILED":
        return "VERIFICATION_FAILED"

    if decision == "NO_EVIDENCE":
        return "INSUFFICIENT_EVIDENCE"

    if decision == "REGENERATE_ANSWER":
        return "ANSWER_NOT_VERIFIED"

    if decision == "UNKNOWN":
        return "AGENT_DID_NOT_RETURN_A_DECISION"

    return decision


# -----------------------------
# CHAT ENDPOINT
# -----------------------------

@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """Submit a student's academic question to VidyaSathi."""

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty.",
        )

    try:
        agent = get_agent()

        result = agent.invoke(
            {
                "query": question,
                "retry_count": 0,
                "answer_retry_count": 0,
            }
        )

        answer = result.get("answer") or ""
        decision = result.get("decision") or "UNKNOWN"
        answer_supported = result.get("answer_supported", False)

        verified = (
            decision == "ANSWER_VERIFIED"
            and answer_supported is True
        )

        status = get_response_status(decision, verified)

        # Success means a verified academic answer was produced.
        success = verified

        if not answer:
            answer = (
                "I could not generate a reliable answer "
                "from the available academic material."
            )

        documents = result.get("relevant_documents") or []

        sources = extract_sources(documents)

        logger.info(
            "Chat result: decision=%s, success=%s, verified=%s, sources=%s",
            decision,
            success,
            verified,
            len(sources),
        )

        return ChatResponse(
            success=success,
            status=status,
            question=question,
            answer=answer,
            verified=verified,
            decision=decision,
            verification_reason=(
                result.get("verification_reason") or ""
            ),
            sources=sources,
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("VidyaSathi agent execution failed.")

        raise HTTPException(
            status_code=500,
            detail=(
                "The academic assistant could not process "
                "this question. Please try again."
            ),
        )
