"""
Main FastAPI Application
Entry point for the Llama Indian History Chatbot backend
"""
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import CORS_ORIGINS, DEBUG
from app.routes.chat import router as chat_router
from app.routes.health import router as health_router
from app.models.llm import ModelManager

# Initialize FastAPI app
app = FastAPI(
    title="Llama Indian History Chatbot API",
    description="AI-powered chatbot for Indian history using fine-tuned Llama model with RAG",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat_router, prefix="/api/v1", tags=["Chat"])
app.include_router(health_router, prefix="/api/v1", tags=["Health"])

# Model manager instance
model_manager = ModelManager()


@app.on_event("startup")
async def startup_event():
    """Initialize model and RAG pipeline on startup"""
    print(">> Starting Llama Indian History Chatbot API...")
    print(f">> Loading model: {model_manager.model_name}")
    # Model will be loaded lazily on first request
    print(">> API ready to accept connections")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    print(">> Shutting down...")
    if model_manager.model:
        del model_manager.model
    if model_manager.tokenizer:
        del model_manager.tokenizer


@app.get("/")
async def root():
    """Root endpoint with API info"""
    return {
        "name": "Llama Indian History Chatbot API",
        "version": "1.0.0",
        "model": "Sumit67/llama-indian-history-v2",
        "status": "running",
        "endpoints": {
            "chat": "/api/v1/chat",
            "stream_chat": "/api/v1/stream-chat",
            "health": "/api/v1/health",
            "upload_docs": "/api/v1/upload-docs",
            "rebuild_index": "/api/v1/rebuild-index",
            "docs": "/docs",
        },
    }
