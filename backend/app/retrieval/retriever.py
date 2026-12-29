
from backend.app.models.embeddings import embed_query
from backend.app.retrieval.vectorstore import collection


def retrieve(
    query: str,
    top_k: int = 10,
    subject: str = None,
    chapter: str = None
):
    """
    Retrieve relevant chunks from the VidyaSathi knowledge base.

    Args:
        query: Student's question.
        top_k: Number of candidate chunks to retrieve.
        subject: Optional subject filter.
        chapter: Optional chapter filter.

    Returns:
        List of retrieved chunks with metadata and distance.
    """

    # Convert the student's question into an embedding
    query_embedding = embed_query(query)

    # Build ChromaDB metadata filters
    filters = {}

    if subject:
        filters["subject"] = subject

    if chapter:
        filters["chapter"] = chapter

    # Prepare ChromaDB search arguments
    search_args = {
        "query_embeddings": [query_embedding],
        "n_results": top_k
    }

    # Apply filters only when provided
    if filters:
        if len(filters) == 1:
            search_args["where"] = filters
        else:
            search_args["where"] = {
                "$and": [
                    {"subject": subject},
                    {"chapter": chapter}
                ]
            }

    # Search ChromaDB
    results = collection.query(**search_args)

    retrieved_chunks = []

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for document, metadata, distance in zip(
        documents,
        metadatas,
        distances
    ):
        retrieved_chunks.append({
            "content": document,
            "metadata": metadata,
            "distance": distance
        })

    return retrieved_chunks
