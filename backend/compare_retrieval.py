
from backend.app.retrieval.vectorstore import collection
from backend.app.models.embeddings import embed_query


QUERIES = [
    "What is a vector clock?",
    "How do vector clocks track causal ordering?",
    "How are vector timestamps updated and compared?",
]


def search(query, subject=None):

    embedding = embed_query(query)

    arguments = {
        "query_embeddings": [embedding],
        "n_results": 10,
        "include": ["documents", "metadatas", "distances"],
    }

    if subject:
        arguments["where"] = {"subject": subject}

    results = collection.query(**arguments)

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for index, (document, metadata, distance) in enumerate(
        zip(documents, metadatas, distances), 1
    ):

        print(f"\nResult {index}")
        print("Distance:", round(distance, 4))
        print("Subject:", metadata.get("subject"))
        print("Chapter:", metadata.get("chapter"))
        print("Source:", metadata.get("source"))
        print("Content:", document[:350])


def main():

    for query in QUERIES:

        print("\n" + "=" * 70)
        print("QUESTION:", query)
        print("=" * 70)

        print("\n--- GLOBAL RETRIEVAL ---")
        search(query)

        print("\n--- DISTRIBUTED SYSTEM ONLY ---")
        search(query, subject="Distributed System")


if __name__ == "__main__":
    main()
