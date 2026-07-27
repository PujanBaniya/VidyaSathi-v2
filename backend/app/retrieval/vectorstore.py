import chromadb


CHROMA_PATH = "./chroma_db"

COLLECTION_NAME = "vidyasathi_knowledge"


client = chromadb.PersistentClient(
    path=CHROMA_PATH
)


collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={
        "description": "VidyaSathi trusted academic knowledge base"
    }
)

from backend.app.models.embeddings import embed_query


def search_knowledge_base(query: str, top_k: int = 5):
    """
    Search the ChromaDB knowledge base using semantic similarity.
    """

    query_embedding = embed_query(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    return results