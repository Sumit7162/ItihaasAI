"""
Health Check Route
Provides API health status and model loading status
"""
import time
from fastapi import APIRouter
from app.models.llm import ModelManager
from app.rag.pipeline import RAGPipeline

model_manager = ModelManager()
rag_pipeline = RAGPipeline()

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
    index_loaded = False
    index_size = 0
    
    if rag_pipeline.retriever.index is not None:
        index_loaded = True
        index_size = rag_pipeline.retriever.index.ntotal
    
    return {
        "initialized": rag_pipeline.is_initialized,
        "index_loaded": index_loaded,
        "index_size": index_size,
        "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
        "documents_path": str(rag_pipeline.retriever.documents_path),
    }
