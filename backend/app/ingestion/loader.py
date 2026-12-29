
import fitz
from pathlib import Path


def load_pdf(
    file_path: str,
    subject: str = "General",
    chapter: str = "Unknown",
):
    """
    Extract text from every page of a PDF.

    Returns a list of dictionaries containing:
    - text
    - page
    - source
    - subject
    - chapter
    """

    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Not a PDF file: {file_path}")

    pages = []

    with fitz.open(pdf_path) as document:

        for page_number, page in enumerate(document, start=1):

            text = page.get_text("text")

            if text.strip():
                pages.append({
                    "text": text,
                    "page": page_number,
                    "source": pdf_path.name,
                    "subject": subject,
                    "chapter": chapter,
                })

    return pages
