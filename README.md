# IthaasAI

A chatbot for Indian history. It searches a library of about 490 Wikipedia articles, answers with a Llama 3.2 3B model tuned on Indian history, and shows the passages it used.

```
React website (Vercel)  ->  Gradio Space (Hugging Face ZeroGPU)  ->  hybrid search + Llama 3.2 3B + LoRA
```

- Model: [Sumit67/llama-indian-history-v4](https://huggingface.co/Sumit67/llama-indian-history-v4)
- Space: [Sumit67/ithaas-ai](https://huggingface.co/spaces/Sumit67/ithaas-ai)

## Folders

| Folder | What it is |
|---|---|
| `frontend/` | React + Vite website |
| `space/` | The app that runs on Hugging Face, and its deploy script |
| `backend/` | Search code used by the Space, plus a FastAPI version of the chatbot for local use |
| `backend/scripts/` | Builds the article library and tests the search |
| `training/` | Fine-tuning script that runs on a Kaggle GPU |
| `docs/` | Older project notes |

## Run the website

```bash
cd frontend
npm install
npm run dev
```

It uses the live Space, so no model or token is needed on your computer. Hugging Face limits how many free GPU questions each visitor can ask per day.

## Deploy the website on Vercel

Import this repository and set **Root Directory** to `frontend`. Vercel detects the rest. No environment variables are required; set `VITE_HF_SPACE` only to use a different Space.

## Search

Each question is searched by meaning (`bge-small-en-v1.5` + FAISS) and by exact words (BM25). The two lists are merged, then a cross-encoder picks up to seven passages. Short passages are joined with the text that follows them. Unrelated questions get no passages.

Before searching, a small set of rules (`backend/app/rag/agent.py`) decides what a message needs: small talk gets a ready reply, "in one word", "in points" or "in detail" changes the last answer, and anything else is searched. Broad questions are answered in parts such as What, Why, How and Results (`sections.py`), because the model was trained on one-paragraph answers and stops there.

The library and index are generated, not stored in Git:

```bash
cd backend
python -m venv venv
venv/Scripts/activate            # macOS and Linux: source venv/bin/activate
pip install -r requirements.txt
python scripts/collect_wikipedia.py   # about 40 minutes, can be resumed
python scripts/eval_rag.py            # builds the index if needed, then tests it
```

Update the Space with `python space/deploy.py` (needs `hf auth login`). Add `--code` to skip the large files.

## Results

45 factual questions written for this project, scored by whether the key fact appears in the answer:

| Setup | Correct |
|---|---|
| Tuned model + search | 44 / 45 |
| Base model + search | 43 / 45 |
| Tuned model alone | 34 / 45 |
| Base model alone | 32 / 45 |

These were measured with an earlier prompt. With the current longer passages, the tuned model scored 45 / 45. Search finds the facts; tuning mostly changes the writing style. The top two are effectively tied. The model still makes mistakes, so check the passages.

## Train the model

`training/train.py` runs on a Kaggle T4 in about an hour and compares the result with the base model:

```bash
kaggle kernels push -p training --accelerator NvidiaTeslaT4
```

## Credits

Library text is from Wikipedia, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Training data is [wizardoftrap/indianHistoryEnhanced](https://huggingface.co/datasets/wizardoftrap/indianHistoryEnhanced), which states no licence. Built with Llama.
