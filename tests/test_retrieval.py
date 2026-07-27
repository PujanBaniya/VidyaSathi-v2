from backend.app.retrieval.vectorstore import search_knowledge_base


query = "What is Remote Procedure Call (RPC)?"


results = search_knowledge_base(
    query,
    top_k=5
)


documents = results["documents"][0]
metadatas = results["metadatas"][0]
distances = results["distances"][0]


print("\n" + "=" * 70)
print(f"QUERY: {query}")
print("=" * 70)


for i, (document, metadata, distance) in enumerate(
    zip(documents, metadatas, distances)
):

    print("\n" + "-" * 70)

    print(f"RESULT {i + 1}")

    print(f"Source: {metadata['source']}")
    print(f"Page: {metadata['page']}")
    print(f"Chunk: {metadata['chunk']}")
    print(f"Distance: {distance:.4f}")

    print("\nContent:")
    print(document[:700])