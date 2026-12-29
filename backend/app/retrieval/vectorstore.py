
import chromadb

from backend.app.models.embeddings import embed_query


# --------------------------------------------------
# CHROMADB CONFIGURATION
# --------------------------------------------------

CHROMA_PATH = "./chroma_db"

COLLECTION_NAME = "vidyasathi_knowledge"


client = chromadb.PersistentClient(
    path=CHROMA_PATH
)


collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={
        "description": (
            "VidyaSathi multi-subject academic knowledge base"
        )
    }
)


# --------------------------------------------------
# BUILD METADATA FILTER
# --------------------------------------------------

def build_metadata_filter(subject=None, chapter=None):
    """
    Build ChromaDB metadata filters.

    Examples:
        subject = "Computer Networks"

        subject = "Computer Networks"
        chapter = "Chapter 1"
    """

    conditions = []

    if subject:
        conditions.append({
            "subject": subject
        })

    if chapter:
        conditions.append({
            "chapter": chapter
        })

    if not conditions:
        return None

    if len(conditions) == 1:
        return conditions[0]

    return {
        "$and": conditions
    }


# --------------------------------------------------
# SEARCH KNOWLEDGE BASE
# --------------------------------------------------

def search_knowledge_base(
    query: str,
    top_k: int = 5,
    subject: str = None,
    chapter: str = None,
):
    """
    Search academic notes using semantic similarity.

    Optional filters:
    - subject
    - chapter

    If no filters are provided, search all subjects.
    """

    query_embedding = embed_query(query)

    metadata_filter = build_metadata_filter(
        subject=subject,
        chapter=chapter,
    )

    query_arguments = {
        "query_embeddings": [query_embedding],
        "n_results": top_k,
    }

    if metadata_filter:
        query_arguments["where"] = metadata_filter

    results = collection.query(
        **query_arguments
    )

    return results
