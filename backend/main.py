from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.quiz import router as quiz_router
from backend.app.api.chat import router as chat_router

app = FastAPI(
    title="VidyaSathi API",
    description="Academic AI Assistant powered by Agentic RAG",
    version="1.0.0",
)

# CORS configuration for frontend integration.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this to your frontend origin before deployment.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(quiz_router)


@app.get("/")
def root():
    return {
        "success": True,
        "message": "Welcome to VidyaSathi API",
    }


@app.get("/health")
def health():
    return {
        "success": True,
        "status": "healthy",
    }