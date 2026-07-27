from backend.app.ingestion.loader import load_pdf
from backend.app.ingestion.splitter import split_documents


PDF_PATH = r"C:\Users\hp\OneDrive\Desktop\major project\VidyaSathi\backend\data\documents\notes\2.1[RPC & RMI].pdf"


# Load PDF
pages = load_pdf(PDF_PATH)

print(f"Pages loaded: {len(pages)}")


# Split into chunks
documents = split_documents(pages)

print(f"Chunks created: {len(documents)}")


# Display first 3 chunks
for i, document in enumerate(documents[:3]):

    print("\n" + "=" * 60)

    print(f"Chunk {i + 1}")

    print("Metadata:")
    print(document.metadata)

    print("\nContent:")
    print(document.page_content[:500])