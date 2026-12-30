"""
Chat API Routes
Handles chat interactions, streaming responses, and session management
"""
import json
import logging
import time
from typing import Optional, AsyncGenerator
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.models.llm import ModelManager
from app.rag.pipeline import build_messages, rag_pipeline
from app.utils.memory import session_manager

model_manager = ModelManager()
from app.config import MAX_NEW_TOKENS, TEMPERATURE, HISTORY_DOCS_DIR

logger = logging.getLogger(__name__)
router = APIRouter()


# --- Request/Response Models ---

class ChatRequest(BaseModel):
    """Chat request model"""
    message: str
    session_id: Optional[str] = None
    max_tokens: Optional[int] = MAX_NEW_TOKENS
    temperature: Optional[float] = TEMPERATURE
    use_rag: Optional[bool] = True


class ChatResponse(BaseModel):
    """Chat response model"""
    response: str
    session_id: str
    sources: list = []


class StreamChunk(BaseModel):
    """Streaming response chunk"""
    type: str  # "token", "done", "error", "sources"
    content: str = ""
    sources: list = []
    session_id: Optional[str] = None


def find_passages(request: ChatRequest, history: list) -> list:
    """Search the document library. The chat still works if the search fails."""
    if not request.use_rag:
        return []
    try:
        return rag_pipeline.retrieve(request.message, history)
    except Exception:
        logger.exception("RAG retrieval failed")
        return []


def list_sources(chunks: list) -> list:
    """Sources shown to the user, one per article"""
    sources = {}
    for c in chunks:
        sources.setdefault(c["title"], {
            "source": c["title"], "section": c["section"], "url": c["url"],
            "relevance_score": round(c["score"], 3),
        })
    return list(sources.values())


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Non-streaming chat endpoint
    Returns complete response after generation
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Get or create session
    session = session_manager.get_or_create_session(request.session_id)

    try:
        # Find relevant passages
        history = session.get_messages()
        chunks = find_passages(request, history)
        messages = build_messages(request.message, chunks, history)

        # Add user message to session
        session.add_message("user", request.message)

        # Generate response
        response = model_manager.generate(
            messages=messages,
            max_new_tokens=request.max_tokens,
            temperature=request.temperature,
        )

        # Add assistant response to session
        session.add_message("assistant", response)

        # Auto-rename session based on first message
        if len(session.messages) <= 2:
            session.title = request.message[:50] + ("..." if len(request.message) > 50 else "")

        return ChatResponse(
            response=response,
            session_id=session.session_id,
            sources=list_sources(chunks),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


@router.post("/stream-chat")
async def stream_chat(request: ChatRequest):
    """
    Streaming chat endpoint
    Returns response as Server-Sent Events stream
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Get or create session
    session = session_manager.get_or_create_session(request.session_id)

    async def generate_stream() -> AsyncGenerator[str, None]:
        """Generate streaming response"""
        try:
            # Find relevant passages
            history = session.get_messages()
            chunks = find_passages(request, history)
            sources = list_sources(chunks)
            messages = build_messages(request.message, chunks, history)

            # Add user message to session
            session.add_message("user", request.message)

            # Auto-rename session
            if len(session.messages) <= 2:
                session.title = request.message[:50] + ("..." if len(request.message) > 50 else "")

            # Stream generated tokens
            full_response = ""
            for token in model_manager.generate_stream(
                messages=messages,
                max_new_tokens=request.max_tokens,
                temperature=request.temperature,
            ):
                full_response += token
                chunk = StreamChunk(type="token", content=token)
                yield f"data: {chunk.model_dump_json()}\n\n"

            # Send sources after completion
            if sources:
                sources_chunk = StreamChunk(type="sources", sources=sources)
                yield f"data: {sources_chunk.model_dump_json()}\n\n"

            # Add assistant response to session
            session.add_message("assistant", full_response)

            # Send done signal with session_id
            done_chunk = StreamChunk(
                type="done",
                content="",
                sources=sources,
                session_id=session.session_id,
            )
            yield f"data: {done_chunk.model_dump_json()}\n\n"

        except Exception as e:
            error_chunk = StreamChunk(type="error", content=str(e))
            yield f"data: {error_chunk.model_dump_json()}\n\n"

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/upload-docs")
async def upload_documents(files: list[UploadFile] = File(...)):
    """
    Upload document files for RAG indexing
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    saved_files = []
    for file in files:
        if not file.filename.endswith(".txt"):
            continue

        file_path = HISTORY_DOCS_DIR / file.filename
        content = await file.read()

        with open(file_path, "wb") as f:
            f.write(content)

        saved_files.append(str(file_path))

    # Rebuild index
    added = rag_pipeline.add_documents(saved_files)

    return {
        "message": "Documents uploaded successfully",
        "files_saved": saved_files,
        "chunks_added": added,
    }


@router.post("/rebuild-index")
async def rebuild_index():
    """Force rebuild the FAISS index from all documents"""
    try:
        rag_pipeline.initialize(force_rebuild=True)
        return {
            "message": "Index rebuilt successfully",
            "index_size": rag_pipeline.index.ntotal,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Index rebuild failed: {str(e)}")


# --- Session Management Endpoints ---

@router.get("/sessions")
async def list_sessions():
    """List all active chat sessions"""
    return {"sessions": session_manager.list_sessions()}


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Get a specific session's details"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session.to_dict()


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a session"""
    session_manager.delete_session(session_id)
    return {"message": "Session deleted"}


@router.post("/sessions/{session_id}/rename")
async def rename_session(session_id: str, title: str = Form(...)):
    """Rename a session"""
    success = session_manager.rename_session(session_id, title)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"message": "Session renamed"}
