"""
FAISS Retriever Module
Handles vector indexing, similarity search, and document retrieval
"""
import os
import pickle
import numpy as np
from typing import List, Dict, Any, Optional
import faiss
from pathlib import Path

from app.config import FAISS_INDEX_DIR, TOP_K_RETRIEVAL
from app.rag.embeddings import EmbeddingManager
import logging

logger = logging.getLogger(__name__)


class Document:
    """Simple document container"""
    def __init__(self, content: str, metadata: Dict[str, Any] = None):
        self.content = content
        self.metadata = metadata or {}
        self.page_content = content  # LangChain compatibility

    def __repr__(self):
        return f"Document(content={self.content[:50]}..., metadata={self.metadata})"


class FAISSRetriever:
    """
    FAISS-based vector store for document retrieval
    Supports building index, saving/loading, and similarity search
    """

    def __init__(self):
        self.embedding_manager = EmbeddingManager()
        self.index: Optional[faiss.Index] = None
        self.documents: List[Document] = []
        self.index_path = FAISS_INDEX_DIR / "faiss_index.bin"
        self.documents_path = FAISS_INDEX_DIR / "documents.pkl"

    def build_index(self, documents: List[Document]) -> None:
        """
        Build FAISS index from documents

        Args:
            documents: List of Document objects to index
        """
        logger.info(f"Building FAISS index with {len(documents)} documents")

        # Generate embeddings for all documents
        texts = [doc.content for doc in documents]
        embeddings = self.embedding_manager.embed_texts(texts)

        # Create FAISS index
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)  # Inner product (cosine similarity with normalized vectors)
        self.index.add(embeddings.astype(np.float32))

        self.documents = documents
        logger.info(f"FAISS index built with {self.index.ntotal} vectors")

    def save_index(self) -> None:
        """Save FAISS index and documents to disk"""
        if self.index is None:
            raise ValueError("No index to save")

        # Save FAISS index
        faiss.write_index(self.index, str(self.index_path))

        # Save documents
        with open(self.documents_path, "wb") as f:
            pickle.dump(self.documents, f)

        logger.info(f"Index saved to {self.index_path}")

    def load_index(self) -> bool:
        """
        Load FAISS index and documents from disk

        Returns:
            True if loaded successfully, False otherwise
        """
        if not self.index_path.exists() or not self.documents_path.exists():
            logger.warning("No saved index found")
            return False

        try:
            # Load FAISS index
            self.index = faiss.read_index(str(self.index_path))

            # Load documents
            with open(self.documents_path, "rb") as f:
                self.documents = pickle.load(f)

            logger.info(f"Index loaded with {self.index.ntotal} vectors")
            return True

        except Exception as e:
            logger.error(f"Failed to load index: {str(e)}")
            return False

    def similarity_search(
        self,
        query: str,
        k: int = TOP_K_RETRIEVAL,
    ) -> List[Document]:
        """
        Search for similar documents given a query

        Args:
            query: Search query text
            k: Number of top results to return

        Returns:
            List of most similar Document objects
        """
        if self.index is None:
            if not self.load_index():
                raise ValueError("No index available. Build or load index first.")

        # Embed the query
        query_embedding = self.embedding_manager.embed_query(query)

        # Search
        scores, indices = self.index.search(query_embedding.astype(np.float32), k)

        # Return top documents
        results = []
        for idx, score in zip(indices[0], scores[0]):
            if idx != -1 and idx < len(self.documents):
                doc = self.documents[idx]
                doc.metadata["score"] = float(score)
                results.append(doc)

        return results

    def get_relevant_context(self, query: str, k: int = TOP_K_RETRIEVAL) -> str:
        """
        Get concatenated relevant context from documents

        Args:
            query: Search query
            k: Number of documents to retrieve

        Returns:
            Concatenated text context
        """
        documents = self.similarity_search(query, k)

        if not documents:
            return ""

        # Format context with sources
        context_parts = []
        for i, doc in enumerate(documents, 1):
            source = doc.metadata.get("source", "Unknown")
            context_parts.append(f"[Source {i}: {source}]\n{doc.content}")

        return "\n\n".join(context_parts)
