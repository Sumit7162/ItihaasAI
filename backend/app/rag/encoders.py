"""The two small search models, run with ONNX Runtime on the CPU.

They deliberately do not use PyTorch. On ZeroGPU, running a PyTorch model on the CPU before a GPU
is attached makes PyTorch remember "0 GPUs", and every answer then fails with
"No CUDA GPUs are available".
"""
import os
from pathlib import Path
from typing import List

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer


def cpu_count() -> int:
    """CPUs this program may really use. In a container os.cpu_count() reports the whole machine,
    and starting that many threads on a small share of it is several times slower."""
    count = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        if quota != "max":
            count = min(count, max(1, round(int(quota) / int(period))))
    except (OSError, ValueError):
        pass
    return count


class _Encoder:
    def __init__(self, name: str):
        self.tokenizer = Tokenizer.from_file(hf_hub_download(name, "tokenizer.json"))
        self.tokenizer.enable_truncation(512)
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = min(cpu_count(), 8)
        self.session = ort.InferenceSession(
            hf_hub_download(name, "onnx/model.onnx"), options, providers=["CPUExecutionProvider"]
        )

    def _run(self, texts: list) -> np.ndarray:
        encoded = self.tokenizer.encode_batch(texts)
        return self.session.run(None, {
            "input_ids": np.array([e.ids for e in encoded], dtype=np.int64),
            "attention_mask": np.array([e.attention_mask for e in encoded], dtype=np.int64),
            "token_type_ids": np.array([e.type_ids for e in encoded], dtype=np.int64),
        })[0]


class Embedder(_Encoder):
    """Turns text into vectors for searching by meaning (for bge models: first token, normalised)."""

    @property
    def dimension(self) -> int:
        return self.encode(["size"]).shape[1]

    def encode(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        # Similar lengths go together, so batches need little padding.
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        parts = [self._run([texts[i] for i in order[s:s + batch_size]])[:, 0] for s in range(0, len(order), batch_size)]
        vectors = np.concatenate(parts).astype("float32")
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
        out = np.empty_like(vectors)
        out[order] = vectors
        return out


class Reranker(_Encoder):
    """Scores how well each passage answers a question."""

    def score(self, query: str, passages: List[str]) -> np.ndarray:
        return self._run([(query, p) for p in passages])[:, 0]
