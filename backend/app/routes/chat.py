"""
Chat API Routes
Handles chat interactions, streaming responses, and session management
"""
import json
import time
from typing import Optional, AsyncGenerator
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.models.llm import ModelManager
from app.rag.pipeline import RAGPipeline
from app.utils.memory import session_manager

model_manager = ModelManager()
rag_pipeline = RAGPipeline()
from app.config import MAX_NEW_TOKENS, TEMPERATURE, HISTORY_DOCS_DIR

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
        # Ensure RAG is initialized
        if request.use_rag:
            try:
                rag_pipeline.initialize()
            except Exception as e:
                print(f"RAG initialization failed: {e}")

        # Get conversation history
        history = session.get_history()

        # Get augmented prompt with RAG context
        if request.use_rag:
            prompt = rag_pipeline.get_augmented_prompt(request.message, history)
        else:
            prompt = f"""You are an Indian History Assistant. Answer the following question about Indian history.

Previous Conversation:
{history if history else "None"}

User Question: {request.message}

Assistant Answer:"""

        # Add user message to session
        session.add_message("user", request.message)

        # Generate response
        response = model_manager.generate(
            prompt=prompt,
            max_new_tokens=request.max_tokens,
            temperature=request.temperature,
        )

        # Add assistant response to session
        session.add_message("assistant", response)

        # Auto-rename session based on first message
        if len(session.messages) <= 2:
            session.title = request.message[:50] + ("..." if len(request.message) > 50 else "")

        # Get source citations if RAG was used
        sources = []
        if request.use_rag and rag_pipeline.retriever.index is not None:
            try:
                docs = rag_pipeline.retriever.similarity_search(request.message)
                for doc in docs:
                    source = doc.metadata.get("source", "Unknown")
                    score = doc.metadata.get("score", 0)
                    sources.append({"source": source, "relevance_score": round(score, 3)})
            except Exception:
                pass

        return ChatResponse(
            response=response,
            session_id=session.session_id,
            sources=sources,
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
            # Initialize RAG
            sources = []
            if request.use_rag:
                try:
                    rag_pipeline.initialize()
                except Exception as e:
                    print(f"RAG initialization failed: {e}")

            # Get conversation history
            history = session.get_history()

            # Get augmented prompt
            if request.use_rag:
                prompt = rag_pipeline.get_augmented_prompt(request.message, history)
            else:
                prompt = f"""You are an Indian History Assistant. Answer the following question about Indian history.

Previous Conversation:
{history if history else "None"}

User Question: {request.message}

Assistant Answer:"""

            # Add user message to session
            session.add_message("user", request.message)

            # Get sources if RAG was used
            if request.use_rag and rag_pipeline.retriever.index is not None:
                try:
                    docs = rag_pipeline.retriever.similarity_search(request.message)
                    for doc in docs:
                        source = doc.metadata.get("source", "Unknown")
                        score = doc.metadata.get("score", 0)
                        sources.append({"source": source, "relevance_score": round(score, 3)})
                except Exception:
                    pass

            # Auto-rename session
            if len(session.messages) <= 2:
                session.title = request.message[:50] + ("..." if len(request.message) > 50 else "")

            # Stream generated tokens
            full_response = ""
            for token in model_manager.generate_stream(
                prompt=prompt,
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
            "index_size": rag_pipeline.retriever.index.ntotal if rag_pipeline.retriever.index else 0,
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
