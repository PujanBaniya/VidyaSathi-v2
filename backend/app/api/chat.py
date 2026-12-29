
import logging
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.app.agent.graph import build_agent_graph

from backend.app.visual.visual_retriever import (
    load_image_manifest,
    resolve_image_path,
)

from backend.app.services.chat_history import (
    get_student,
    get_conversation_messages,
    save_chat_turn,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["Chat"],
)


# --------------------------------------------------
# 1. AGENT INITIALIZATION
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_agent():
    """Build the LangGraph agent once and reuse it."""
    return build_agent_graph()


# --------------------------------------------------
# 2. REQUEST MODEL
# --------------------------------------------------

class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="The student's academic question",
    )

    student_id: str = Field(
        ...,
        min_length=36,
        max_length=36,
        description="The student's unique ID",
    )

    conversation_id: str | None = Field(
        default=None,
        description="Existing conversation ID. Omit to start a new conversation.",
    )


# --------------------------------------------------
# 3. RESPONSE MODELS
# --------------------------------------------------

class SourceResponse(BaseModel):
    document: str
    page: Any = None
    excerpt: str = ""


class VisualResponse(BaseModel):
    image_id: str
    image_url: str
    source: str
    page: Any = None
    subject: str = ""
    width: int | None = None
    height: int | None = None


class ChatResponse(BaseModel):
    success: bool
    status: str
    question: str
    answer: str
    verified: bool
    decision: str
    verification_reason: str
    sources: list[SourceResponse]
    visuals: list[VisualResponse] = Field(default_factory=list)

    student_id: str
    conversation_id: str


# --------------------------------------------------
# 4. DOCUMENT FIELD HELPERS
# --------------------------------------------------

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


# --------------------------------------------------
# 5. SOURCE EXTRACTION
# --------------------------------------------------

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


# --------------------------------------------------
# 6. RESPONSE STATUS HANDLING
# --------------------------------------------------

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


# --------------------------------------------------
# 7. CHAT ENDPOINT
# --------------------------------------------------

@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """Process an academic question and save its conversation."""

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty.",
        )

    # --------------------------------------------------
    # VALIDATE STUDENT
    # --------------------------------------------------

    student = get_student(request.student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found. Create a student first.",
        )

    # --------------------------------------------------
    # VALIDATE EXISTING CONVERSATION
    # --------------------------------------------------

    if request.conversation_id:

        existing_conversation = get_conversation_messages(
            request.student_id,
            request.conversation_id,
        )

        if existing_conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found for this student.",
            )

    try:

        # --------------------------------------------------
        # RUN AGENTIC RAG
        # --------------------------------------------------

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

        answer_supported = result.get(
            "answer_supported",
            False,
        )

        verified = (
            decision == "ANSWER_VERIFIED"
            and answer_supported is True
        )

        status = get_response_status(
            decision,
            verified,
        )

        success = verified

        if not answer:
            answer = (
                "I could not generate a reliable answer "
                "from the available academic material."
            )

        # --------------------------------------------------
        # EXTRACT ACADEMIC SOURCES
        # --------------------------------------------------

        documents = result.get("relevant_documents") or []

        sources = extract_sources(documents)

        # --------------------------------------------------
        # VISUAL RESPONSE
        # --------------------------------------------------

        visuals = []

        if (
            verified
            and result.get("visual_required", False)
        ):

            for visual in result.get("visuals", []):

                image_id = visual.get("image_id")

                if not image_id:
                    continue

                visuals.append(
                    VisualResponse(
                        image_id=image_id,
                        image_url=f"/api/visuals/{image_id}",
                        source=visual.get("source", ""),
                        page=visual.get("page"),
                        subject=visual.get("subject", ""),
                        width=visual.get("width"),
                        height=visual.get("height"),
                    )
                )

        # --------------------------------------------------
        # SAVE CHAT HISTORY
        # --------------------------------------------------

        try:

            saved_conversation_id = save_chat_turn(
                student_id=request.student_id,
                conversation_id=request.conversation_id,
                question=question,
                answer=answer,
                visuals=[
                    visual.model_dump()
                    for visual in visuals
                ],
            )

        except ValueError as error:

            logger.exception("Chat history validation failed.")

            raise HTTPException(
                status_code=400,
                detail=str(error),
            )

        except Exception:

            logger.exception("Failed to save chat history.")

            raise HTTPException(
                status_code=500,
                detail="The answer was generated, but chat history could not be saved.",
            )

        # --------------------------------------------------
        # LOGGING
        # --------------------------------------------------

        logger.info(
            "Chat result: decision=%s, success=%s, "
            "verified=%s, student_id=%s, "
            "conversation_id=%s, visual_required=%s, "
            "visuals=%s, detected_subjects=%s, "
            "detected_chapters=%s, sources=%s",
            decision,
            success,
            verified,
            request.student_id,
            saved_conversation_id,
            result.get("visual_required", False),
            len(visuals),
            result.get("detected_subjects", []),
            result.get("detected_chapters", []),
            len(sources),
        )

        # --------------------------------------------------
        # FINAL API RESPONSE
        # --------------------------------------------------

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
            visuals=visuals,
            student_id=request.student_id,
            conversation_id=saved_conversation_id,
        )

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "VidyaSathi agent execution failed."
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "The academic assistant could not process "
                "this question. Please try again."
            ),
        )


# --------------------------------------------------
# 8. SERVE EXTRACTED PDF IMAGES
# --------------------------------------------------

@router.get("/visuals/{image_id}")
def get_visual(image_id: str):
    """Serve an extracted PDF image using its manifest ID."""

    manifest = load_image_manifest()

    record = next(
        (
            item
            for item in manifest
            if item.get("image_id") == image_id
        ),
        None,
    )

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Visual not found.",
        )

    image_path = resolve_image_path(
        record.get("image_path", "")
    )

    if image_path is None:
        raise HTTPException(
            status_code=404,
            detail="Visual image file not found.",
        )

    extension = image_path.suffix.lower()

    media_types = {
        ".jpeg": "image/jpeg",
        ".jpg": "image/jpeg",
        ".png": "image/png",
    }

    media_type = media_types.get(extension)

    if media_type is None:
        raise HTTPException(
            status_code=415,
            detail="Unsupported image format.",
        )

    return FileResponse(
        path=str(image_path),
        media_type=media_type,
        filename=image_path.name,
    )
