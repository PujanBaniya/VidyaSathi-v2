
import fitz
import re

from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
DOCUMENTS_DIR = BACKEND_DIR / "data" / "documents"

PATTERNS = [
    r"open systems interconnection",
    r"osi reference model",
    r"seven.layer model",
    r"seven layers",
    r"physical layer.{0,100}data link layer",
    r"application layer.{0,100}presentation layer",
]

def search_pdf(pdf_path):
    results = []

    try:
        with fitz.open(pdf_path) as document:
            for page_number, page in enumerate(document, start=1):
                text = page.get_text("text")
                normalized = re.sub(r"\s+", " ", text)

                matched = [
                    pattern
                    for pattern in PATTERNS
                    if re.search(pattern, normalized, re.IGNORECASE)
                ]

                if matched:
                    results.append({
                        "source": pdf_path.name,
                        "source_path": pdf_path.relative_to(
                            DOCUMENTS_DIR
                        ).as_posix(),
                        "page": page_number,
                        "matches": matched,
                        "text": normalized[:1200],
                        "has_text": bool(normalized.strip()),
                    })

    except Exception as error:
        print(f"ERROR: {pdf_path.name}: {error}")

    return results


def main():
    pdf_files = sorted(DOCUMENTS_DIR.rglob("*.pdf"))

    print("=" * 70)
    print("VIDYASATHI - OSI SOURCE PAGE FINDER")
    print("=" * 70)
    print(f"PDF files found: {len(pdf_files)}")

    all_results = []

    for pdf_path in pdf_files:
        results = search_pdf(pdf_path)
        all_results.extend(results)

    for result in all_results:
        print("\n" + "-" * 70)
        print(f"PDF: {result['source']}")
        print(f"Page: {result['page']}")
        print(f"Matched patterns: {result['matches']}")
        print(f"Text available: {result['has_text']}")
        print("PAGE TEXT:")
        print(result["text"])

    print("\n" + "=" * 70)
    print(f"Total matching pages: {len(all_results)}")


if __name__ == "__main__":
    main()
