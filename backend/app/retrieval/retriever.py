from backend.app.models.embeddings import embed_query
from backend.app.retrieval.vectorstore import collection


def retrieve(query: str, top_k: int = 10):
    """
    Retrieve the most relevant chunks from the VidyaSathi
    knowledge base for a student's query.

    Args:
        query: Student's question.
        top_k: Number of candidate chunks to retrieve.

    Returns:
        List of retrieved chunks with metadata and distance.
    """

    # Convert student's question into an embedding
    query_embedding = embed_query(query)

    # Search ChromaDB
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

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