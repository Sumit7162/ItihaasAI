"""
RAG Pipeline Module
Hybrid search: meaning (embeddings + FAISS) and exact words (BM25), merged and then reranked.
"""
import json
import logging
import re
import threading
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from app.rag.encoders import Embedder, Reranker
from app.config import (
    CANDIDATES,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DATA_DIR,
    EMBEDDING_MODEL,
    FAISS_INDEX_DIR,
    HISTORY_DOCS_DIR,
    MIN_RERANK_SCORE,
    RERANKER_MODEL,
    MIN_PASSAGE_CHARS,
    TOP_K_RETRIEVAL,
)

logger = logging.getLogger(__name__)

WIKIPEDIA_FILE = DATA_DIR / "wikipedia.jsonl"
INDEX_FILE = FAISS_INDEX_DIR / "hybrid.faiss"
CHUNKS_FILE = FAISS_INDEX_DIR / "hybrid_chunks.jsonl"

# Keep identical to SYSTEM in training/train.py, which the model is trained with.
SYSTEM_PROMPT = (
    "You are an Indian History Assistant, a knowledgeable AI specialized in Indian history. "
    "You provide accurate, detailed, and educational answers about Indian history topics. "
    "Use the provided context to inform your answers when available. "
    "Answer in a clear, engaging, and informative manner suitable for students and history enthusiasts."
)

STOPWORDS = set(
    "a an and are as at be by did do does for from had has have he her his how in is it its me of on or she "
    "that the their them they this to was were what when where which who whom whose why will with tell about "
    "explain describe".split()
)
FOLLOW_UP = re.compile(r"\b(he|him|his|she|her|hers|it|its|they|them|their|this|that|these|those|there)\b", re.I)


def tokenize(text: str) -> List[str]:
    """Lowercase words with accents removed, so 'Harṣa' matches 'Harsa'."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    words = [w for w in re.findall(r"[a-z0-9]+", text) if w not in STOPWORDS]
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words]


def build_messages(
    query: str,
    chunks: Optional[List[Dict]] = None,
    history: Optional[List[Dict[str, str]]] = None,
    style: str = "",
) -> List[Dict[str, str]]:
    """Build the chat messages sent to the model. `style` replaces the default way of answering."""
    question = query.strip()
    if chunks and style:
        context = "\n\n".join(f"{c['title']} - {c['section']}\n{c['text']}" for c in chunks)
        question = (
            f"Context:\n{context}\n\nQuestion: {question}\n\n{style} Take facts only from the context, not from memory, "
            "and do not mention the context."
        )
    elif chunks:
        context = "\n\n".join(f"{c['title']} - {c['section']}\n{c['text']}" for c in chunks)
        question = (
            f"Context:\n{context}\n\n"
            "Using the facts in the context above, write a detailed, well organised answer to the question.\n"
            "- Start with a direct answer in one or two sentences.\n"
            "- Then explain fully in separate paragraphs, covering the background, main events, people, causes and "
            "results where they matter. Leave out any part the context says nothing about.\n"
            "- Cover every relevant fact in the context, with names, dates and places. For a simple factual "
            "question one or two paragraphs are enough.\n"
            "- Take facts only from the context, not from memory. State family relations exactly as the context "
            "gives them, and say when something is a legend or disputed.\n"
            "- If the context does not contain the answer, say that you could not find it in your sources. "
            "Do not mention the context itself.\n\n"
            f"Question: {question}"
        )
    elif style:
        question = f"{question}\n\n{style}"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        *(history or []),
        {"role": "user", "content": question},
    ]


class RAGPipeline:
    """Loads the document library and finds the best passages for a question."""

    def __init__(self):
        self._lock = threading.RLock()
        self._embedder = None
        self._reranker = None
        self._bm25: Optional[BM25Okapi] = None
        self.index: Optional[faiss.Index] = None
        self.chunks: List[Dict] = []

    @property
    def is_initialized(self) -> bool:
        return self.index is not None

    # --- Models (loaded on first use) ---

    @property
    def embedder(self):
        if self._embedder is None:
            self._embedder = Embedder(EMBEDDING_MODEL)
        return self._embedder

    @property
    def reranker(self):
        if self._reranker is None:
            self._reranker = Reranker(RERANKER_MODEL)
        return self._reranker

    # --- Building and loading ---

    def initialize(self, force_rebuild: bool = False) -> None:
        """Load the saved index, or build it from the documents."""
        with self._lock:
            if self.is_initialized and not force_rebuild:
                return
            if not force_rebuild and INDEX_FILE.exists() and CHUNKS_FILE.exists():
                chunks = [json.loads(line) for line in CHUNKS_FILE.read_text(encoding="utf-8").splitlines()]
                index = faiss.read_index(str(INDEX_FILE))
                if index.ntotal == len(chunks):
                    self._use(index, chunks)
                    return
                logger.warning("Saved index does not match its chunks, rebuilding")
            chunks = self._split(self._load_documents())
            if not chunks:
                raise RuntimeError(f"No documents found in {DATA_DIR}")
            index = faiss.IndexFlatIP(self.embedder.dimension)
            index.add(self._embed(chunks))
            self._use(index, chunks)
            self._save()
            print(f"RAG index built with {len(chunks)} chunks")

    def add_documents(self, file_paths: List[str]) -> int:
        """Add .txt files to the index. Returns the number of chunks added."""
        docs = [self._read_txt(Path(p)) for p in file_paths]
        with self._lock:
            self.initialize()
            # Files already indexed (for example by the build above) are not added twice.
            known = {c["title"] for c in self.chunks if not c["url"]}
            new = self._split([d for d in docs if d["title"] not in known])
            if new:
                self.index.add(self._embed(new))
                self._use(self.index, self.chunks + new)
                self._save()
            return len(new)

    @staticmethod
    def _read_txt(path: Path) -> Dict:
        title = path.stem.replace("_", " ").title()
        return {"title": title, "url": "", "sections": [["Overview", path.read_text(encoding="utf-8")]]}

    def _load_documents(self) -> List[Dict]:
        docs = [self._read_txt(p) for p in sorted(HISTORY_DOCS_DIR.glob("*.txt"))]
        if WIKIPEDIA_FILE.exists():
            docs += [json.loads(line) for line in WIKIPEDIA_FILE.read_text(encoding="utf-8").splitlines()]
        return docs

    def _split(self, docs: List[Dict]) -> List[Dict]:
        # Imported here because it is only needed to build the index, and it can load
        # PyTorch models, which breaks ZeroGPU (see encoders.py).
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP, separators=["\n\n", "\n", ". ", " ", ""]
        )
        return [
            {"title": d["title"], "section": heading, "url": d["url"], "text": text.strip()}
            for d in docs
            for heading, body in d["sections"]
            for text in splitter.split_text(body)
            if len(text.strip()) > 60
        ]

    @staticmethod
    def _full_text(chunk: Dict) -> str:
        """The passage with its article and section, so it makes sense on its own."""
        return f"{chunk['title']} - {chunk['section']}: {chunk['text']}"

    def _embed(self, chunks: List[Dict]) -> np.ndarray:
        return self.embedder.encode([self._full_text(c) for c in chunks])

    def _use(self, index: faiss.Index, chunks: List[Dict]) -> None:
        self._bm25 = BM25Okapi([tokenize(self._full_text(c)) for c in chunks])
        self.chunks, self.index = chunks, index

    def _save(self) -> None:
        FAISS_INDEX_DIR.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(INDEX_FILE))
        with open(CHUNKS_FILE, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in self.chunks)

    # --- Searching ---

    def _by_meaning(self, query: str, k: int) -> List[int]:
        # bge models expect this instruction in front of questions, but not passages.
        text = f"Represent this sentence for searching relevant passages: {query}" if "bge" in EMBEDDING_MODEL else query
        vector = self.embedder.encode([text])
        return [int(i) for i in self.index.search(vector, k)[1][0] if i >= 0]

    def _by_words(self, query: str, k: int) -> List[int]:
        scores = self._bm25.get_scores(tokenize(query))
        return [int(i) for i in np.argsort(-scores)[:k] if scores[i] > 0]

    def _hybrid(self, query: str, k: int) -> List[int]:
        """Merge both searches by rank (reciprocal rank fusion)."""
        fused: Dict[int, float] = {}
        for ranking in (self._by_meaning(query, k), self._by_words(query, k)):
            for rank, i in enumerate(ranking):
                fused[i] = fused.get(i, 0.0) + 1.0 / (60 + rank)
        return sorted(fused, key=fused.get, reverse=True)[:k]

    def retrieve(
        self, query: str, history: Optional[List[Dict[str, str]]] = None, k: int = TOP_K_RETRIEVAL,
        candidates: int = CANDIDATES, titles: Optional[set] = None,
    ) -> List[Dict]:
        """Return the best passages for a question, each with a relevance score. Empty if none fit.

        `titles` limits the search to those articles.
        """
        self.initialize()
        query = query.strip()
        # "And his edicts?" means nothing alone, so search with the previous question too.
        previous = [m["content"] for m in history or [] if m["role"] == "user"]
        if previous and (FOLLOW_UP.search(query) or len(tokenize(query)) < 2):
            query = f"{previous[-1]} {query}"
        if titles:
            ids = [i for i in self._hybrid(query, 1000) if self.chunks[i]["title"] in titles][:candidates]
        else:
            ids = self._hybrid(query, candidates)
        if not ids:
            return []
        scores = self.reranker.score(query, [self._full_text(self.chunks[i]) for i in ids])
        ranked = sorted(zip(scores, ids), reverse=True)
        results, used = [], set()
        for score, i in ranked:
            if len(results) == k or score < MIN_RERANK_SCORE:
                break
            if i not in used:
                text, ids = self._widen(i, used)
                used.update(ids)
                results.append({**self.chunks[i], "text": text, "score": float(score)})
        return results

    def _widen(self, i: int, used: set) -> Tuple[str, List[int]]:
        """Join a short passage with the text that follows it in the same section.

        A section's first piece can be a single sentence, too little to answer from.
        """
        first, text, ids = self.chunks[i], self.chunks[i]["text"], [i]
        for j in range(i + 1, len(self.chunks)):
            following = self.chunks[j]
            same_section = (following["title"], following["section"]) == (first["title"], first["section"])
            if len(text) >= MIN_PASSAGE_CHARS or not same_section or j in used:
                break
            more = following["text"]
            # Neighbouring pieces can repeat the text where they were cut.
            overlap = next((n for n in range(min(len(text), len(more), 200), 0, -1) if text.endswith(more[:n])), 0)
            more = more[overlap:]
            text += more if overlap or more[:1] in ".,;" else " " + more
            ids.append(j)
        return text.lstrip(". "), ids


# One shared instance, so the models and index are only loaded once.
rag_pipeline = RAGPipeline()
