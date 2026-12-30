"""
Health Check Route
Provides API health status and model loading status
"""
import time
from fastapi import APIRouter
from app.config import DATA_DIR, EMBEDDING_MODEL, RERANKER_MODEL
from app.rag.pipeline import rag_pipeline
from app.routes.chat import model_manager

router = APIRouter()
start_time = time.time()

@router.get("/health")
async def health_check():
    """Health check endpoint returning system status"""
    uptime = time.time() - start_time
    
    return {
        "status": "healthy",
        "service": "Llama Indian History Chatbot API",
        "version": "1.0.0",
        "uptime_seconds": round(uptime, 2),
        "model_loaded": model_manager.is_loaded,
        "rag_initialized": rag_pipeline.is_initialized,
        "timestamp": time.time(),
    }


@router.get("/health/model")
async def model_status():
    """Get detailed model status"""
    import torch
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return {
        "model_name": model_manager.model_name,
        "is_loaded": model_manager.is_loaded,
        "device": device.upper(),
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "gpu_memory_gb": round(torch.cuda.get_device_properties(0).total_memory / 1e9, 1) if torch.cuda.is_available() else None,
        "model_type": f"Hugging Face Transformers ({device.upper()})",
    }


@router.get("/health/rag")
async def rag_status():
    """Get RAG system status"""
    return {
        "initialized": rag_pipeline.is_initialized,
        "index_loaded": rag_pipeline.is_initialized,
        "index_size": rag_pipeline.index.ntotal if rag_pipeline.is_initialized else 0,
        "embedding_model": EMBEDDING_MODEL,
        "reranker_model": RERANKER_MODEL,
        "documents_path": str(DATA_DIR),
    }
