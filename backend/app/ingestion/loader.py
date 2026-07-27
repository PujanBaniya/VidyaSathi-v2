import fitz
from pathlib import Path


def load_pdf(file_path: str):
    """
    Extract text from every page of a PDF.

    Returns:
        list[dict]: Each item contains:
        - text
        - page
        - source
    """

    document = fitz.open(file_path)

    pages = []

    for page_number, page in enumerate(document):

        text = page.get_text()

        if text.strip():

            pages.append({
                "text": text,
                "page": page_number + 1,
                "source": Path(file_path).name
            })

    document.close()

    return pages