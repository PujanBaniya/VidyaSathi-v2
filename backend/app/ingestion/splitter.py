from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_documents(pages):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=150
    )

    documents = []

    for page in pages:

        chunks = splitter.create_documents(
            [page["text"]]
        )

        for chunk in chunks:

            chunk.metadata = {
                "source": page["source"],
                "page": page["page"]
            }

            documents.append(chunk)

    return documents