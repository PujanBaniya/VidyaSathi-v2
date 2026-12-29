import fitz
import json
import hashlib

from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[2]
DOCUMENTS_DIR = BACKEND_DIR / "data" / "documents"
OUTPUT_DIR = BACKEND_DIR / "data" / "extracted_images"
MANIFEST_PATH = OUTPUT_DIR / "image_manifest.json"

# Vector objects within this distance can belong to the same figure.
VECTOR_MERGE_GAP = 24

# Avoid extracting tiny decorative elements or nearly full-page regions.
MIN_FIGURE_WIDTH = 80
MIN_FIGURE_HEIGHT = 80
MIN_FIGURE_AREA_RATIO = 0.01
MAX_FIGURE_AREA_RATIO = 0.70

# Render vector crops at twice the PDF's normal resolution.
RENDER_SCALE = 2


def get_pdf_details(pdf_path: Path):
    relative_path = pdf_path.relative_to(DOCUMENTS_DIR)

    subject = (
        relative_path.parts[0]
        if len(relative_path.parts) > 1
        else "General"
    )

    return subject, pdf_path.stem, relative_path.as_posix()


def merge_vector_drawings(drawings):
    """Group nearby PDF vector drawing objects into figure regions."""

    clusters = []

    for drawing in drawings:
        try:
            rect = fitz.Rect(drawing["rect"])
        except (KeyError, TypeError, ValueError):
            continue

        if rect.is_empty or rect.is_infinite:
            continue

        clusters.append({
            "rect": rect,
            "count": 1,
        })

    # Repeatedly merge nearby regions until no more merges are possible.
    changed = True

    while changed:
        changed = False
        merged = []

        while clusters:
            current = clusters.pop(0)
            current_rect = current["rect"]

            index = 0

            while index < len(clusters):
                other = clusters[index]
                expanded = fitz.Rect(current_rect)
                expanded.x0 -= VECTOR_MERGE_GAP
                expanded.y0 -= VECTOR_MERGE_GAP
                expanded.x1 += VECTOR_MERGE_GAP
                expanded.y1 += VECTOR_MERGE_GAP

                if expanded.intersects(other["rect"]):
                    current["rect"] |= other["rect"]
                    current["count"] += other["count"]
                    clusters.pop(index)
                    current_rect = current["rect"]
                    changed = True
                else:
                    index += 1

            merged.append(current)

        clusters = merged

    return clusters


def extract_vector_figures(
    document,
    page,
    page_number,
    pdf_hash,
    subject,
    chapter,
    source,
    source_path,
):
    """Render only grouped vector-figure regions, not full PDF pages."""

    records = []

    try:
        drawings = page.get_drawings()
    except Exception as error:
        print(f"  Could not inspect vector drawings: {error}")
        return records

    if not drawings:
        return records

    clusters = merge_vector_drawings(drawings)
    page_area = page.rect.width * page.rect.height

    subject_dir = OUTPUT_DIR / subject
    subject_dir.mkdir(parents=True, exist_ok=True)

    figure_index = 0

    for cluster in clusters:
        rect = fitz.Rect(cluster["rect"])
        area_ratio = (rect.width * rect.height) / page_area

        if rect.width < MIN_FIGURE_WIDTH:
            continue

        if rect.height < MIN_FIGURE_HEIGHT:
            continue

        if area_ratio < MIN_FIGURE_AREA_RATIO:
            continue

        if area_ratio > MAX_FIGURE_AREA_RATIO:
            continue

        # A figure usually contains several drawing objects.
        if cluster["count"] < 3:
            continue

        # Add a small margin so labels and borders are not clipped.
        rect.x0 = max(page.rect.x0, rect.x0 - 12)
        rect.y0 = max(page.rect.y0, rect.y0 - 12)
        rect.x1 = min(page.rect.x1, rect.x1 + 12)
        rect.y1 = min(page.rect.y1, rect.y1 + 12)

        figure_index += 1

        filename = (
            f"{pdf_hash}_page_{page_number:04d}_"
            f"vector_figure_{figure_index:03d}.png"
        )

        image_path = subject_dir / filename

        try:
            pixmap = page.get_pixmap(
                matrix=fitz.Matrix(RENDER_SCALE, RENDER_SCALE),
                clip=rect,
                alpha=False,
            )

            pixmap.save(image_path)

            record = {
                "image_id": filename,
                "image_path": image_path.relative_to(
                    BACKEND_DIR
                ).as_posix(),
                "source": source,
                "source_path": source_path,
                "subject": subject,
                "chapter": chapter,
                "page": page_number,
                "width": pixmap.width,
                "height": pixmap.height,
                "format": "png",
                "kind": "vector_crop",
                "xref": None,
                "page_text": page.get_text("text")[:5000],
                "image_rects": [{
                    "x0": rect.x0,
                    "y0": rect.y0,
                    "x1": rect.x1,
                    "y1": rect.y1,
                }],
                "drawing_count": cluster["count"],
            }

            records.append(record)

            print(
                f"  Vector figure extracted: {filename} "
                f"({pixmap.width}x{pixmap.height}, "
                f"{cluster['count']} drawing objects)"
            )

        except Exception as error:
            print(f"  Vector crop failed: {error}")

    return records


def extract_images_from_pdf(pdf_path: Path):
    print("\n" + "=" * 60)
    print(f"Processing PDF: {pdf_path.name}")
    print("=" * 60)

    subject, chapter, source_path = get_pdf_details(pdf_path)
    extracted_records = []

    pdf_hash = hashlib.sha256(
        source_path.encode("utf-8")
    ).hexdigest()[:16]

    with fitz.open(pdf_path) as document:
        print(f"Pages: {len(document)}")

        for page_index, page in enumerate(document):
            page_number = page_index + 1

            # ------------------------------------------
            # A. Extract embedded raster images
            # ------------------------------------------

            images = page.get_images(full=True)

            print(
                f"Page {page_number}: "
                f"{len(images)} embedded images"
            )

            seen_xrefs = set()

            for image_index, image_info in enumerate(images):
                xref = image_info[0]

                if xref <= 0 or xref in seen_xrefs:
                    continue

                seen_xrefs.add(xref)

                try:
                    image_data = document.extract_image(xref)

                    width = image_data["width"]
                    height = image_data["height"]

                    if width < 80 or height < 80:
                        continue

                    extension = image_data["ext"]
                    subject_dir = OUTPUT_DIR / subject
                    subject_dir.mkdir(parents=True, exist_ok=True)

                    filename = (
                        f"{pdf_hash}_page_{page_number:04d}_"
                        f"image_{image_index + 1:03d}_"
                        f"xref_{xref}.{extension}"
                    )

                    image_path = subject_dir / filename
                    image_path.write_bytes(image_data["image"])

                    image_rects = page.get_image_rects(xref)

                    record = {
                        "image_id": filename,
                        "image_path": image_path.relative_to(
                            BACKEND_DIR
                        ).as_posix(),
                        "source": pdf_path.name,
                        "source_path": source_path,
                        "subject": subject,
                        "chapter": chapter,
                        "page": page_number,
                        "width": width,
                        "height": height,
                        "format": extension,
                        "kind": "embedded_image",
                        "xref": xref,
                        "page_text": page.get_text("text")[:5000],
                        "image_rects": [
                            {
                                "x0": rect.x0,
                                "y0": rect.y0,
                                "x1": rect.x1,
                                "y1": rect.y1,
                            }
                            for rect in image_rects
                        ],
                    }

                    extracted_records.append(record)

                    print(
                        f"  Embedded image: {filename} "
                        f"({width}x{height})"
                    )

                except Exception as error:
                    print(
                        f"  Embedded image extraction failed "
                        f"(xref={xref}): {error}"
                    )

            # ------------------------------------------
            # B. Extract vector-based figures
            # ------------------------------------------

            vector_records = extract_vector_figures(
                document=document,
                page=page,
                page_number=page_number,
                pdf_hash=pdf_hash,
                subject=subject,
                chapter=chapter,
                source=pdf_path.name,
                source_path=source_path,
            )

            extracted_records.extend(vector_records)

    print(
        f"Total figures extracted from {pdf_path.name}: "
        f"{len(extracted_records)}"
    )

    return extracted_records


def extract_all_pdf_images():
    if not DOCUMENTS_DIR.exists():
        raise FileNotFoundError(
            f"PDF directory not found: {DOCUMENTS_DIR}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(DOCUMENTS_DIR.rglob("*.pdf"))

    print("\n" + "=" * 60)
    print("VIDYASATHI PDF FIGURE EXTRACTION")
    print("=" * 60)
    print(f"PDF directory: {DOCUMENTS_DIR}")
    print(f"PDF files found: {len(pdf_files)}")

    all_records = []
    failed_files = []

    for pdf_path in pdf_files:
        try:
            all_records.extend(
                extract_images_from_pdf(pdf_path)
            )
        except Exception as error:
            failed_files.append({
                "file": str(pdf_path),
                "error": str(error),
            })
            print(f"PDF failed: {pdf_path.name}: {error}")

    with open(
        MANIFEST_PATH,
        "w",
        encoding="utf-8",
    ) as manifest_file:
        json.dump(
            all_records,
            manifest_file,
            indent=4,
            ensure_ascii=False,
        )

    embedded_count = sum(
        1 for item in all_records
        if item.get("kind") == "embedded_image"
    )

    vector_count = sum(
        1 for item in all_records
        if item.get("kind") == "vector_crop"
    )

    print("\n" + "=" * 60)
    print("EXTRACTION SUMMARY")
    print("=" * 60)
    print(f"PDF files: {len(pdf_files)}")
    print(f"Failed PDFs: {len(failed_files)}")
    print(f"Embedded images: {embedded_count}")
    print(f"Vector figure crops: {vector_count}")
    print(f"Total manifest records: {len(all_records)}")
    print(f"Manifest: {MANIFEST_PATH}")

    if failed_files:
        print("\nFailed files:")
        for item in failed_files:
            print(f"- {item['file']}: {item['error']}")


if __name__ == "__main__":
    extract_all_pdf_images()