"""
    It process the pdf and store the chunks and embeddings in ChromaDB for later retrieval.
"""

from pathlib import Path
from backend.app.ingestion.loader import load_pdf
from backend.app.ingestion.splitter import split_documents
from backend.app.models.embeddings import embed_documents
from backend.app.retrieval.vectorstore import collection


def index_pdf(file_path: str):

    print(f"\nProcessing: {file_path}")

    # 1. Extract pages
    pages = load_pdf(file_path)

    print(f"Pages loaded: {len(pages)}")

    # 2. Split into chunks
    documents = split_documents(pages)

    print(f"Chunks created: {len(documents)}")

    if not documents:
        print("No text found in PDF.")
        return

    # 3. Extract text
    texts = [
        document.page_content
        for document in documents
    ]

    # 4. Generate embeddings
    print("Generating embeddings...")

    embeddings = embed_documents(texts)

    # 5. Prepare IDs and metadata
    ids = []
    metadatas = []

    source_name = Path(file_path).name

    for i, document in enumerate(documents):

        chunk_id = f"{source_name}_chunk_{i}"

        ids.append(chunk_id)

        metadatas.append({
            "source": source_name,
            "page": document.metadata["page"],
            "chunk": i
        })

    # 6. Store in ChromaDB
    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print(f"Stored {len(documents)} chunks in ChromaDB.")