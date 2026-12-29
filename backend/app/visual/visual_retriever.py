import json
import logging

from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]

MANIFEST_PATH = (
    BACKEND_DIR
    / "data"
    / "extracted_images"
    / "image_manifest.json"
)

IMAGE_OUTPUT_DIR = (
    BACKEND_DIR
    / "data"
    / "extracted_images"
)


def load_image_manifest() -> list[dict]:
    if not MANIFEST_PATH.exists():
        logger.warning("Image manifest not found: %s", MANIFEST_PATH)
        return []

    try:
        with open(MANIFEST_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            logger.error("Image manifest must contain a JSON list.")
            return []

        return data

    except (OSError, json.JSONDecodeError):
        logger.exception("Could not load image manifest.")
        return []


def get_document_metadata(document: Any) -> dict:
    if isinstance(document, dict):
        metadata = document.get("metadata", {})
    else:
        metadata = getattr(document, "metadata", {})

    return metadata if isinstance(metadata, dict) else {}


def normalize_source_path(source_path: str) -> str:
    return str(source_path or "").replace("\\", "/").strip().lower()


def resolve_image_path(image_path: str) -> Path | None:
    if not image_path:
        return None

    relative_path = Path(image_path)

    if relative_path.is_absolute() or ".." in relative_path.parts:
        return None

    image_root = IMAGE_OUTPUT_DIR.resolve()
    resolved_path = (BACKEND_DIR / relative_path).resolve()

    try:
        resolved_path.relative_to(image_root)
    except ValueError:
        return None

    if resolved_path.is_file():
        return resolved_path

    return None


def retrieve_visuals(
    documents: list,
    max_visuals: int = 3,
) -> list[dict]:
    """
    Retrieve extracted figures from:
    1. The exact source PDF page used by RAG.
    2. The immediately adjacent page, for vector crops only.

    Exact-page matches always have priority.
    """

    if not documents:
        return []

    manifest = load_image_manifest()

    if not manifest:
        return []

    relevant_pages = set()

    for document in documents:
        metadata = get_document_metadata(document)

        source_path = normalize_source_path(
            metadata.get("source_path")
        )

        page = metadata.get("page")

        if not source_path or page is None:
            continue

        try:
            page_number = int(page)
        except (TypeError, ValueError):
            continue

        relevant_pages.add((source_path, page_number))

    if not relevant_pages:
        return []

    candidates = []

    for record in manifest:
        if not isinstance(record, dict):
            continue

        source_path = normalize_source_path(
            record.get("source_path")
        )

        try:
            image_page = int(record.get("page"))
        except (TypeError, ValueError):
            continue

        kind = record.get("kind", "embedded_image")

        exact_match = (
            source_path,
            image_page,
        ) in relevant_pages

        adjacent_vector_match = (
            kind == "vector_crop"
            and any(
                source_path == doc_source
                and abs(image_page - doc_page) == 1
                for doc_source, doc_page in relevant_pages
            )
        )

        if not exact_match and not adjacent_vector_match:
            continue

        resolved_path = resolve_image_path(
            record.get("image_path", "")
        )

        if resolved_path is None:
            logger.warning(
                "Image file not found: %s",
                record.get("image_path"),
            )
            continue

        # Exact matches rank before adjacent-page matches.
        priority = 0 if exact_match else 1

        candidates.append((
            priority,
            record,
            resolved_path,
        ))

    candidates.sort(
        key=lambda item: (
            item[0],
            item[1].get("kind") != "vector_crop",
        )
    )

    results = []
    seen_images = set()

    for priority, record, resolved_path in candidates:
        image_id = record.get("image_id")

        if not image_id or image_id in seen_images:
            continue

        seen_images.add(image_id)

        results.append({
            "image_id": image_id,
            "image_path": str(resolved_path),
            "source": record.get("source", ""),
            "source_path": record.get("source_path", ""),
            "page": record.get("page"),
            "subject": record.get("subject", ""),
            "width": record.get("width"),
            "height": record.get("height"),
            "format": record.get("format", ""),
            "kind": record.get("kind", "embedded_image"),
            "match_type": (
                "exact_page" if priority == 0
                else "adjacent_vector_page"
            ),
        })

        if len(results) >= max_visuals:
            break

    logger.info(
        "Visual retrieval: %s images matched across %s relevant pages.",
        len(results),
        len(relevant_pages),
    )

    for item in results:
        logger.info(
            "Selected visual: %s | page=%s | kind=%s | match=%s",
            item["image_id"],
            item["page"],
            item["kind"],
            item["match_type"],
        )

    return results