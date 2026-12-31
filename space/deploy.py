"""Upload the Space: this folder plus the backend's search code, index and the adapter."""
import sys
from pathlib import Path
from huggingface_hub import CommitOperationAdd, HfApi

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parent / "backend"
ADAPTER = HERE.parent.parent / "training_output_v4" / "adapter"
files = {n: HERE / n for n in ("app.py", "requirements.txt", "README.md")}
files |= {f"app/{n}": BACKEND / "app" / n for n in ("__init__.py", "config.py", "rag/__init__.py", "rag/agent.py", "rag/encoders.py", "rag/pipeline.py", "rag/sections.py")}
files |= {f"faiss_index/{n}": BACKEND / "faiss_index" / n for n in ("hybrid.faiss", "hybrid_chunks.jsonl")}
files |= {f"adapter/{n}": ADAPTER / n for n in ("adapter_config.json", "adapter_model.safetensors")}
if "--code" in sys.argv:  # skip the large files
    files = {k: v for k, v in files.items() if not k.startswith(("faiss_index/", "adapter/"))}
print(HfApi().create_commit("Sumit67/ithaas-ai", [CommitOperationAdd(k, str(v)) for k, v in files.items()],
                            commit_message="Update IthaasAI", repo_type="space").commit_url)
