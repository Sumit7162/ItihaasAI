"""
RAG Pipeline Module
Handles document processing, chunking, and context retrieval
Integrates LangChain, SentenceTransformer embeddings, and FAISS vector store
"""
import os
import glob
from typing import List, Optional
from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from app.config import CHUNK_SIZE, CHUNK_OVERLAP, HISTORY_DOCS_DIR, FAISS_INDEX_DIR, TOP_K_RETRIEVAL, EMBEDDING_MODEL
import logging

logger = logging.getLogger(__name__)


class _RetrieverWrapper:
    """Wrapper around LangChain FAISS providing the expected interface.

    This wrapper ensures that:
    - .index is accessible (None when uninitialized, raw FAISS Index when built)
    - .index.ntotal works after initialization
    - .similarity_search() returns Document objects with score in metadata
    - .documents_path is available for health checks
    - The retriever is never None (always a valid object)
    """

    def __init__(self, vectorstore: Optional[FAISS] = None, documents_path: Optional[Path] = None):
        self._vectorstore = vectorstore
        self.documents_path = documents_path

    @property
    def index(self):
        """Return the raw FAISS index or None if not built."""
        if self._vectorstore is None:
            return None
        return self._vectorstore.index

    def similarity_search(self, query: str, k: int = TOP_K_RETRIEVAL) -> List[Document]:
        """Search for similar documents, adding scores to metadata."""
        if self._vectorstore is None:
            return []
        docs_with_scores = self._vectorstore.similarity_search_with_score(query, k=k)
        results = []
        for doc, score in docs_with_scores:
            doc.metadata["score"] = float(score)
            results.append(doc)
        return results

    def similarity_search_with_score(self, query: str, k: int = TOP_K_RETRIEVAL) -> List:
        """Search returning (Document, score) tuples."""
        if self._vectorstore is None:
            return []
        return self._vectorstore.similarity_search_with_score(query, k=k)

    def _set_vectorstore(self, vectorstore: FAISS) -> None:
        """Set the underlying vector store (used by RAGPipeline)."""
        self._vectorstore = vectorstore


class RAGPipeline:
    """
    End-to-end RAG pipeline using LangChain components.

    Uses:
    - HuggingFaceEmbeddings (sentence-transformers/all-MiniLM-L6-v2)
    - FAISS vector store
    - RecursiveCharacterTextSplitter

    Exposes:
        rag.initialize(force_rebuild=True)
        rag.retriever.index.ntotal  (after initialization)
    """

    def __init__(self):
        # LangChain SentenceTransformer embeddings
        self.embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

        # LangChain text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", ".", " ", ""],
            length_function=len,
        )

        # Retriever wrapper (never None - provides safe defaults)
        self._retriever = _RetrieverWrapper(
            vectorstore=None,
            documents_path=FAISS_INDEX_DIR / "faiss_index.pkl",
        )

        self._initialized = False

    # --- Public API ---

    @property
    def retriever(self) -> _RetrieverWrapper:
        """Access the retriever (wrapper around LangChain FAISS).

        Enables rag.retriever.index.ntotal after initialization.
        """
        return self._retriever

    @property
    def is_initialized(self) -> bool:
        """Check if RAG pipeline is initialized."""
        return self._initialized

    def initialize(self, force_rebuild: bool = False) -> None:
        """
        Initialize the RAG pipeline.
        Loads existing FAISS index or builds from history documents.

        Args:
            force_rebuild: If True, rebuild index from scratch.
        """
        if self._initialized and not force_rebuild:
            return

        if force_rebuild or not self._try_load_index():
            print("Building RAG index from history documents...")
            raw_docs = self.load_documents()
            chunks = self.chunk_documents(raw_docs)
            if chunks:
                self.build_faiss_index(chunks)
                self._save_index()
                print(f"RAG index built with {len(chunks)} chunks")
            else:
                print("No documents found. Run without RAG context.")

        self._initialized = True

    def load_documents(self) -> List[Document]:
        """
        Load documents from the history docs directory.

        Returns:
            List of LangChain Document objects loaded from .txt files.
        """
        documents = []
        doc_files = glob.glob(str(HISTORY_DOCS_DIR / "*.txt"))

        if not doc_files:
            logger.warning(f"No document files found in {HISTORY_DOCS_DIR}")
            return []

        for file_path in doc_files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    text = f.read()

                filename = Path(file_path).stem
                documents.append(Document(
                    page_content=text,
                    metadata={"source": filename},
                ))
                logger.info(f"Loaded {file_path}")
            except Exception as e:
                logger.error(f"Error loading {file_path}: {str(e)}")

        return documents

    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split documents into overlapping chunks using RecursiveCharacterTextSplitter.

        Args:
            documents: List of Document objects to split.

        Returns:
            List of chunked Document objects.
        """
        if not documents:
            return []
        return self.text_splitter.split_documents(documents)

    def build_faiss_index(self, chunks: List[Document]) -> None:
        """
        Build a FAISS vector store from document chunks.

        Args:
            chunks: List of chunked Document objects to index.
        """
        if not chunks:
            raise ValueError("No chunks to index")

        vectorstore = FAISS.from_documents(chunks, self.embeddings)
        self._retriever._set_vectorstore(vectorstore)
        logger.info(f"FAISS index built with {vectorstore.index.ntotal} vectors")

    def similarity_search(self, query: str, k: int = TOP_K_RETRIEVAL) -> List[Document]:
        """
        Search for documents similar to the query.

        Args:
            query: Search query text.
            k: Number of top results to return.

        Returns:
            List of Document objects with relevance scores in metadata.
        """
        return self._retriever.similarity_search(query, k=k)

    def query(self, question: str) -> str:
        """
        Query the RAG system and get context-augmented prompt.

        Args:
            question: User's question.

        Returns:
            Augmented prompt string with relevant context included.
        """
        context = self.get_relevant_context(question)
        return self._build_augmented_prompt(question, context)

    def get_relevant_context(self, query: str, k: int = TOP_K_RETRIEVAL) -> str:
        """
        Get concatenated relevant context from documents.

        Args:
            query: Search query.
            k: Number of documents to retrieve.

        Returns:
            Concatenated text context with source citations.
        """
        documents = self.similarity_search(query, k)
        if not documents:
            return ""

        context_parts = []
        for i, doc in enumerate(documents, 1):
            source = doc.metadata.get("source", "Unknown")
            context_parts.append(f"[Source {i}: {source}]\n{doc.page_content}")

        return "\n\n".join(context_parts)

    def get_augmented_prompt(self, query: str, history: str = "") -> str:
        """
        Create an augmented prompt with RAG context for LLM generation.

        Args:
            query: User's question.
            history: Previous conversation context.

        Returns:
            Augmented prompt string with system instructions and context.
        """
        try:
            context = self.get_relevant_context(query)
        except Exception as e:
            logger.warning(f"RAG retrieval failed: {str(e)}")
            context = ""

        return self._build_augmented_prompt(query, context, history)

    def add_documents(self, file_paths: List[str]) -> int:
        """
        Add new documents and update the FAISS index.

        Args:
            file_paths: List of paths to document files.

        Returns:
            Number of chunks added.
        """
        new_docs = []
        for file_path in file_paths:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    text = f.read()
                filename = Path(file_path).stem
                new_docs.append(Document(
                    page_content=text,
                    metadata={"source": filename},
                ))
            except Exception as e:
                logger.error(f"Error processing {file_path}: {str(e)}")

        if not new_docs:
            return 0

        chunks = self.chunk_documents(new_docs)
        if self._retriever.index is not None:
            self._retriever._vectorstore.add_documents(chunks)
        else:
            self.build_faiss_index(chunks)
        self._save_index()
        logger.info(f"Added {len(chunks)} new chunks")
        return len(chunks)

    # --- Internal helpers ---

    def _try_load_index(self) -> bool:
        """Try to load an existing FAISS index from disk."""
        index_dir = FAISS_INDEX_DIR
        index_file = index_dir / "faiss_index.faiss"

        if not index_file.exists():
            logger.info("No existing FAISS index found")
            return False

        try:
            vectorstore = FAISS.load_local(
                str(index_dir),
                self.embeddings,
                index_name="faiss_index",
                allow_dangerous_deserialization=True,
            )
            self._retriever._set_vectorstore(vectorstore)
            logger.info(f"Loaded existing FAISS index with {vectorstore.index.ntotal} vectors")
            return True
        except Exception as e:
            logger.warning(f"Could not load existing index: {str(e)}")
            return False

    def _save_index(self) -> None:
        """Save the FAISS index to disk."""
        if self._retriever._vectorstore is not None:
            FAISS_INDEX_DIR.mkdir(parents=True, exist_ok=True)
            self._retriever._vectorstore.save_local(
                str(FAISS_INDEX_DIR),
                index_name="faiss_index",
            )
            logger.info(f"FAISS index saved to {FAISS_INDEX_DIR}")

    def _build_augmented_prompt(self, query: str, context: str, history: str = "") -> str:
        """Build the full augmented prompt string."""
        system_prompt = (
            "You are an Indian History Assistant, a knowledgeable AI specialized in Indian history. "
            "You provide accurate, detailed, and educational answers about Indian history topics. "
            "Use the provided context to inform your answers when available. "
            "Answer in a clear, engaging, and informative manner suitable for students and history enthusiasts."
        )

        if context:
            context_section = (
                f"\nRelevant Historical Context:\n{context}\n\n"
                "Instructions:\n"
                "- Use the above context to answer the question accurately\n"
                "- Cite specific sources when possible\n"
                "- Provide additional relevant historical details\n"
            )
        else:
            context_section = (
                "\nInstructions:\n"
                "- Answer based on your training knowledge of Indian history\n"
                "- Provide accurate historical information\n"
                "- Include relevant dates, names, and events\n"
            )

        prompt = (
            f"{system_prompt}\n\n"
            f"{context_section}\n\n"
            f"Previous Conversation:\n{history if history else 'No previous conversation.'}\n\n"
            f"User Question: {query}\n\n"
            f"Assistant Answer:"
        )
        return prompt
