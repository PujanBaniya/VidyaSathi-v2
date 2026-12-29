
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_documents(pages):
    """
    Split PDF pages into chunks while preserving metadata.
    """

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=150,
    )

    documents = []

    for page in pages:

        chunks = splitter.create_documents(
            [page["text"]]
        )

        for chunk in chunks:

            chunk.metadata = {
                "source": page["source"],
                "page": int(page["page"]),
                "subject": page.get("subject", "General"),
                "chapter": page.get("chapter", "Unknown"),
            }

            documents.append(chunk)

    return documents
