from backend.app.ingestion.indexer import index_pdf
from backend.app.retrieval.vectorstore import collection


PDF_PATH = r"C:\Users\hp\OneDrive\Desktop\major project\VidyaSathi\backend\data\documents\notes\2.1[RPC & RMI].pdf"


# Index the PDF
index_pdf(PDF_PATH)


# Check database
count = collection.count()

print("\n" + "=" * 60)
print(f"Total chunks currently stored: {count}")