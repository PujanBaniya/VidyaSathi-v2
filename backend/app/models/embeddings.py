from sentence_transformers import SentenceTransformer


MODEL_NAME = "BAAI/bge-small-en-v1.5"


model = SentenceTransformer(MODEL_NAME)


def embed_documents(texts):
    """
    Convert document chunks into embeddings.
    """

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    return embeddings.tolist()


def embed_query(query):
    """
    Convert a student query into an embedding.
    """

    embedding = model.encode(
        query,
        normalize_embeddings=True
    )

    return embedding.tolist()