
from pathlib import Path
from hashlib import sha256

from backend.app.ingestion.loader import load_pdf
from backend.app.ingestion.splitter import split_documents
from backend.app.models.embeddings import embed_documents
from backend.app.retrieval.vectorstore import collection


# --------------------------------------------------
# DOCUMENT DIRECTORY
# --------------------------------------------------

BACKEND_DIR = Path(__file__).resolve().parents[2]

DOCUMENTS_DIR = BACKEND_DIR / "data" / "documents"


# --------------------------------------------------
# GET SUBJECT AND CHAPTER FROM FILE PATH
# --------------------------------------------------

def get_document_details(file_path: Path):
    """
    Example:

    documents/
        Computer Networks/
            Chapter 1.pdf

    Returns:
        subject = Computer Networks
        chapter = Chapter 1
    """

    relative_path = file_path.relative_to(DOCUMENTS_DIR)

    if len(relative_path.parts) > 1:
        subject = relative_path.parts[0]
    else:
        subject = "General"

    chapter = file_path.stem

    return subject, chapter


# --------------------------------------------------
# INDEX ONE PDF
# --------------------------------------------------

def index_pdf(file_path: str):

    pdf_path = Path(file_path).resolve()

    print("\n" + "=" * 60)
    print(f"Processing: {pdf_path.name}")
    print("=" * 60)

    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        return 0

    if pdf_path.suffix.lower() != ".pdf":
        print("Skipping non-PDF file.")
        return 0

    try:

        # 1. Identify subject and chapter
        subject, chapter = get_document_details(pdf_path)

        print(f"Subject: {subject}")
        print(f"Chapter: {chapter}")

        # 2. Extract pages
        pages = load_pdf(
            str(pdf_path),
            subject=subject,
            chapter=chapter,
        )

        print(f"Pages loaded: {len(pages)}")

        if not pages:
            print("No text found in PDF.")
            return 0

        # 3. Split pages into chunks
        documents = split_documents(pages)

        print(f"Chunks created: {len(documents)}")

        if not documents:
            print("No chunks generated.")
            return 0

        # 4. Extract text
        texts = [
            document.page_content
            for document in documents
        ]

        # 5. Generate embeddings
        print("Generating embeddings...")

        embeddings = embed_documents(texts)

        if len(embeddings) != len(texts):
            raise ValueError(
                "Embedding count does not match document count."
            )

        # 6. Prepare unique IDs and metadata
        ids = []
        metadatas = []

        # Relative path ensures that identically named PDFs
        # in different subject folders have different IDs.
        relative_path = pdf_path.relative_to(
            DOCUMENTS_DIR
        ).as_posix()

        document_hash = sha256(
            relative_path.encode("utf-8")
        ).hexdigest()[:16]

        for index, document in enumerate(documents):

            chunk_id = f"{document_hash}_chunk_{index}"

            ids.append(chunk_id)

            metadatas.append({
                "source": document.metadata["source"],
                "source_path": relative_path,
                "subject": document.metadata["subject"],
                "chapter": document.metadata["chapter"],
                "page": int(document.metadata["page"]),
                "chunk": index,
            })

        # 7. Store in ChromaDB
        collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        print(
            f"Successfully indexed {len(documents)} chunks."
        )

        return len(documents)

    except Exception as error:

        print(f"Error indexing {pdf_path.name}: {error}")

        raise


# --------------------------------------------------
# INDEX ALL PDF FILES
# --------------------------------------------------

def index_folder(folder_path: str = None):
    """
    Recursively find and index every PDF file.

    Example:

    documents/
        Computer Networks/
            Chapter 1.pdf
            Chapter 2.pdf

        Operating Systems/
            Chapter 1.pdf
    """

    folder = (
        Path(folder_path).resolve()
        if folder_path
        else DOCUMENTS_DIR
    )

    if not folder.exists():
        raise FileNotFoundError(
            f"Documents directory not found: {folder}"
        )

    pdf_files = sorted(
        folder.rglob("*.pdf")
    )

    print("\n" + "=" * 60)
    print("VIDYASATHI MULTI-SUBJECT DOCUMENT INDEXING")
    print("=" * 60)

    print(f"Documents directory: {folder}")
    print(f"PDF files found: {len(pdf_files)}")

    if not pdf_files:
        print("No PDF files found.")
        return

    total_chunks = 0
    successful_files = 0
    failed_files = []

    for pdf_file in pdf_files:

        try:

            chunks = index_pdf(str(pdf_file))

            if chunks > 0:
                successful_files += 1
                total_chunks += chunks

        except Exception as error:

            failed_files.append({
                "file": str(pdf_file),
                "error": str(error),
            })

    # Final report
    print("\n" + "=" * 60)
    print("INDEXING SUMMARY")
    print("=" * 60)

    print(f"Total PDFs found: {len(pdf_files)}")
    print(f"Successfully indexed: {successful_files}")
    print(f"Total chunks stored: {total_chunks}")
    print(f"Failed PDFs: {len(failed_files)}")

    if failed_files:

        print("\nFailed files:")

        for item in failed_files:
            print(f"- {item['file']}: {item['error']}")


# --------------------------------------------------
# RUN DIRECTLY
# --------------------------------------------------

if __name__ == "__main__":
    index_folder()
