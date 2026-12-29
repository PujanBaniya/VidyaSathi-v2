
from collections import Counter
from pathlib import Path

from backend.app.retrieval.vectorstore import collection, CHROMA_PATH


def inspect_database():
    print("\n" + "=" * 60)
    print("VIDYASATHI CHROMADB DIAGNOSTICS")
    print("=" * 60)

    print("\nDATABASE PATH:")
    print(Path(CHROMA_PATH).resolve())

    total_chunks = collection.count()

    print("\nTOTAL INDEXED CHUNKS:", total_chunks)
    print("COLLECTION NAME:", collection.name)

    if total_chunks == 0:
        print("\nWARNING: The collection is empty.")
        return

    subject_counts = Counter()
    chapter_counts = Counter()
    source_counts = Counter()

    vector_clock_matches = []
    logical_clock_matches = []

    batch_size = 1000

    print("\nScanning indexed documents...")

    for offset in range(0, total_chunks, batch_size):

        results = collection.get(
            limit=batch_size,
            offset=offset,
            include=["metadatas", "documents"]
        )

        metadatas = results.get("metadatas", [])
        documents = results.get("documents", [])

        for metadata, document in zip(metadatas, documents):

            metadata = metadata or {}
            document = document or ""

            subject = metadata.get("subject", "Unknown")
            chapter = metadata.get("chapter", "Unknown")
            source = metadata.get("source", "Unknown")

            subject_counts[subject] += 1
            chapter_counts[(subject, chapter)] += 1
            source_counts[source] += 1

            text = document.casefold()

            if "vector clock" in text or "vector clocks" in text:
                vector_clock_matches.append({
                    "subject": subject,
                    "chapter": chapter,
                    "source": source,
                    "excerpt": document[:500]
                })

            if "logical clock" in text or "lamport" in text:
                logical_clock_matches.append({
                    "subject": subject,
                    "chapter": chapter,
                    "source": source,
                    "excerpt": document[:300]
                })

    print("\n" + "=" * 60)
    print("SUBJECT DISTRIBUTION")
    print("=" * 60)

    for subject, count in subject_counts.most_common():
        print(f"{subject}: {count} chunks")

    print("\n" + "=" * 60)
    print("CHAPTER DISTRIBUTION")
    print("=" * 60)

    for (subject, chapter), count in chapter_counts.most_common():
        print(f"{subject} | {chapter}: {count} chunks")

    print("\n" + "=" * 60)
    print("SOURCE DISTRIBUTION")
    print("=" * 60)

    for source, count in source_counts.most_common():
        print(f"{source}: {count} chunks")

    print("\n" + "=" * 60)
    print("VECTOR CLOCK CONTENT")
    print("=" * 60)

    print("Matching chunks:", len(vector_clock_matches))

    for index, item in enumerate(vector_clock_matches[:10], 1):
        print(f"\nMatch {index}")
        print("Subject:", item["subject"])
        print("Chapter:", item["chapter"])
        print("Source:", item["source"])
        print("Excerpt:", item["excerpt"])

    print("\n" + "=" * 60)
    print("LOGICAL CLOCK / LAMPORT CONTENT")
    print("=" * 60)

    print("Matching chunks:", len(logical_clock_matches))

    for index, item in enumerate(logical_clock_matches[:5], 1):
        print(f"\nMatch {index}")
        print("Subject:", item["subject"])
        print("Chapter:", item["chapter"])
        print("Source:", item["source"])
        print("Excerpt:", item["excerpt"])

    print("\n" + "=" * 60)
    print("DIAGNOSTICS COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    inspect_database()
