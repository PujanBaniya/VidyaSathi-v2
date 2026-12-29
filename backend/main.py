
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.database.connection import init_db

from backend.app.api.quiz import router as quiz_router
from backend.app.api.chat import router as chat_router
from backend.app.api.student import router as student_router
from backend.app.api.history import router as history_router


# Initialize the database when the application starts.
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    print("VidyaSathi chat-history database initialized.")

    yield

    # Application shutdown cleanup can be added here if needed.


# Create FastAPI application.
app = FastAPI(
    title="VidyaSathi API",
    description="Academic AI Assistant powered by Agentic RAG",
    version="1.0.0",
    lifespan=lifespan
)


# Configure CORS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers.
app.include_router(chat_router)
app.include_router(quiz_router)
app.include_router(student_router)
app.include_router(history_router)


# Root endpoint.
@app.get("/")
def root():
    return {
        "success": True,
        "message": "Welcome to VidyaSathi API",
    }


# Health-check endpoint.
@app.get("/health")
def health():
    return {
        "success": True,
        "status": "healthy",
    }
