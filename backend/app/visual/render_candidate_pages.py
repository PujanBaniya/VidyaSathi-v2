
import fitz

from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
DOCUMENTS_DIR = BACKEND_DIR / "data" / "documents"
OUTPUT_DIR = BACKEND_DIR / "data" / "visual_page_previews"

CANDIDATES = [
    {
        "source": "Top Down Approach to Computer Networking.pdf",
        "pages": [80],
    },
    {
        "source": "chapter1_ext.pdf",
        "pages": [29, 30, 31],
    },
    {
        "source": "chapter1_ext (1).pdf",
        "pages": [29, 30, 31],
    },
    {
        "source": "Computer Networks_Tanenbaum_4ed..pdf",
        "pages": [34],
    },
]


def render_pages():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for candidate in CANDIDATES:
        pdf_path = next(
            DOCUMENTS_DIR.rglob(candidate["source"]),
            None
        )

        if pdf_path is None:
            print(f"PDF NOT FOUND: {candidate['source']}")
            continue

        print(f"\nProcessing: {candidate['source']}")

        with fitz.open(pdf_path) as document:
            for page_number in candidate["pages"]:

                if page_number < 1 or page_number > len(document):
                    print(f"Invalid page: {page_number}")
                    continue

                page = document[page_number - 1]

                pixmap = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2),
                    alpha=False
                )

                safe_name = (
                    pdf_path.stem
                    .replace(" ", "_")
                    .replace(".", "_")
                )

                output_path = OUTPUT_DIR / (
                    f"{safe_name}_page_{page_number:03d}.png"
                )

                pixmap.save(output_path)

                print(f"Rendered: {output_path}")


if __name__ == "__main__":
    render_pages()
