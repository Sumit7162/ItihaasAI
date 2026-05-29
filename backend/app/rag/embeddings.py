"""
Embeddings Module
Handles text embeddings using Sentence Transformers for RAG pipeline
"""
import os
import pickle
import numpy as np
from typing import List, Optional
from sentence_transformers import SentenceTransformer
import logging

from app.config import EMBEDDING_MODEL, FAISS_INDEX_DIR

logger = logging.getLogger(__name__)


class EmbeddingManager:
    """
    Manages text embeddings generation using Sentence Transformers
    """

    def __init__(self, model_name: str = EMBEDDING_MODEL):
        self.model_name = model_name
        self.model: Optional[SentenceTransformer] = None
        self._loaded = False
        self.embedding_dim = 384  # Default for all-MiniLM-L6-v2

    @property
    def is_loaded(self) -> bool:
        return self._loaded and self.model is not None

    def load_model(self) -> None:
        """Load the embedding model"""
        if self._loaded:
            return

        logger.info(f"Loading embedding model: {self.model_name}")
        print("Loading embedding model...")

        try:
            self.model = SentenceTransformer(self.model_name)
            self.embedding_dim = self.model.get_sentence_embedding_dimension()
            self._loaded = True
            print(f"Embedding model loaded (dim={self.embedding_dim})")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {str(e)}")
            raise

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for a list of texts

        Args:
            texts: List of text strings to embed

        Returns:
            numpy array of embeddings
        """
        if not self.is_loaded:
            self.load_model()

        embeddings = self.model.encode(
            texts,
            show_progress_bar=False,
            batch_size=32,
            normalize_embeddings=True,
        )
        return embeddings

    def embed_query(self, query: str) -> np.ndarray:
        """
        Generate embedding for a single query

        Args:
            query: Text query to embed

        Returns:
            numpy array of query embedding
        """
        if not self.is_loaded:
            self.load_model()

        embedding = self.model.encode(
            query,
            normalize_embeddings=True,
        )
        return embedding.reshape(1, -1)
