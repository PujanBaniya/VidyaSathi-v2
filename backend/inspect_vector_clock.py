
from collections import Counter

from backend.app.retrieval.vectorstore import collection
from backend.app.models.embeddings import embed_query


KEYWORDS = [
    "vector clock",
    "vector clocks",
    "vector timestamp",
    "version vector",
    "causal ordering",
    "causal relationship",
    "happened before",
    "distributed event ordering",
]


def inspect_keywords():
    print("\n" + "=" * 65)
    print("VECTOR CLOCK RELATED CONTENT SEARCH")
    print("=" * 65)

    total = collection.count()
    matches = Counter()
    printed = set()

    for offset in range(0, total, 1000):

        results = collection.get(
            limit=1000,
            offset=offset,
            include=["documents", "metadatas"]
        )

        documents = results.get("documents", [])
        metadatas = results.get("metadatas", [])

        for document, metadata in zip(documents, metadatas):

            document = document or ""
            metadata = metadata or {}
            text = document.casefold()

            found = [
                keyword for keyword in KEYWORDS
                if keyword in text
            ]

            for keyword in found:
                matches[keyword] += 1

            if found and len(printed) < 20:
                key = (
                    metadata.get("source"),
                    document[:150]
                )

                if key not in printed:
                    printed.add(key)

                    print("\nMatched terms:", found)
                    print("Subject:", metadata.get("subject"))
                    print("Chapter:", metadata.get("chapter"))
                    print("Source:", metadata.get("source"))
                    print("Content:", document[:700])

    print("\n" + "=" * 65)
    print("KEYWORD SUMMARY")
    print("=" * 65)

    for keyword, count in matches.most_common():
        print(f"{keyword}: {count} chunks")


def inspect_semantic_retrieval():

    queries = [
        "What is a vector clock?",
        "How do vector clocks track causal ordering?",
        "How are vector timestamps updated and compared?",
    ]

    print("\n" + "=" * 65)
    print("SEMANTIC RETRIEVAL TEST")
    print("=" * 65)

    for query in queries:

        print("\nQUESTION:", query)

        embedding = embed_query(query)

        results = collection.query(
            query_embeddings=[embedding],
            n_results=10
        )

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
            print("Content:", document[:400])


if __name__ == "__main__":
    inspect_keywords()
    inspect_semantic_retrieval()
