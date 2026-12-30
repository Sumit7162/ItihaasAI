# Project Info

> Older notes about the first version. The current design is in the main [README](../README.md).

This project is an Indian history chatbot built with a React frontend and a Python FastAPI backend. The working system combines:

- A model-powered chat assistant using Hugging Face Transformers
- Retrieval-Augmented Generation (RAG) using local history documents
- FAISS vector search for document retrieval
- A simple session-based chat UI for user interaction

This is the part that is actually used in the working flow.

---

## 1. What this project uses

### Frontend
- React + Vite
- JavaScript/JSX
- Tailwind CSS for styling
- Axios for API calls
- React Router for page navigation

Used files:
- `frontend/src/pages/ChatPage.jsx`
- `frontend/src/context/ChatContext.jsx`
- `frontend/src/services/api.js`
- `frontend/src/hooks/useChat.js`

### Backend
- Python
- FastAPI
- Pydantic
- Uvicorn
- Hugging Face Transformers
- LangChain + FAISS + sentence-transformers

Used files:
- `backend/app/main.py`
- `backend/app/routes/chat.py`
- `backend/app/rag/pipeline.py`
- `backend/app/models/llm.py`
- `backend/app/utils/memory.py`
- `backend/app/config.py`

### Model and RAG stack
- Model: `Sumit67/llama-indian-history-v2` (configured in `backend/app/config.py`)
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- Vector DB: FAISS
- Knowledge source: text files in `backend/data/history_docs/`

---

## 2. How the system works

### Step 1: App startup
When the backend starts, `backend/app/main.py` creates the FastAPI app and includes the routers:

- `/api/v1/chat`
- `/api/v1/stream-chat`
- `/api/v1/health`

The app also creates a `ModelManager` instance.

### Step 2: Model loading
`backend/app/models/llm.py` loads the LLM from Hugging Face.

What it does:
- Detects the available device (`cuda`, `mps`, or `cpu`)
- Loads the tokenizer and model
- Uses LoRA/adapter support if the model is a PEFT adapter
- Prepares generation with temperature, top-p, and repetition penalty

This model is used for answer generation when a user sends a message.

### Step 3: RAG index creation
`backend/app/rag/pipeline.py` builds the retrieval system.

What it does:
- Reads text files from `backend/data/history_docs/`
- Splits them into chunks using `RecursiveCharacterTextSplitter`
- Uses HuggingFace embeddings to convert those chunks into vectors
- Stores them in a FAISS index

If an existing FAISS index is present, it loads that; otherwise it builds it once.

### Step 4: User message request
The frontend sends a POST request to the backend from `frontend/src/services/api.js`.

The request contains:
- `message`
- `session_id` (optional)
- `max_tokens`
- `temperature`
- `use_rag`

The frontend uses streaming for chat replies. The stream endpoint sends tokens in real time.

### Step 5: Prompt augmentation with RAG
In `backend/app/routes/chat.py`:

- It gets or creates the session from `session_manager`
- Gets conversation history
- Calls `rag_pipeline.get_augmented_prompt()`
- Uses retrieval to find relevant historical passages from the document index
- Inserts those passages into the prompt before sending it to the model

This helps the model answer using the project’s dataset instead of guessing.

### Step 6: Model generation
`ModelManager.generate()` or `ModelManager.generate_stream()` runs the model on the incoming prompt.

- It tokenizes the input
- Runs generation with decoding settings
- Returns the generated answer
- For streaming, it yields output tokens one by one to the frontend

### Step 7: Session memory
`backend/app/utils/memory.py` stores chat sessions in memory.

It keeps:
- user messages
- assistant replies
- timestamps
- session titles
- expiry handling for old sessions

This lets the app keep a conversation history during the app lifecycle.

### Step 8: Frontend display
`frontend/src/context/ChatContext.jsx` holds the UI state:

- current messages
- session ID
- streaming state
- loading state
- connection health

It receives streamed tokens and updates the assistant message live.

The main chat screen is in `frontend/src/pages/ChatPage.jsx`.

---

## 3. Main project structure

```text
llama-indian-history-chatbot/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── main.py
│   │   ├── models/
│   │   │   └── llm.py
│   │   ├── rag/
│   │   │   └── pipeline.py
│   │   ├── routes/
│   │   │   ├── chat.py
│   │   │   └── health.py
│   │   └── utils/
│   │       └── memory.py
│   ├── data/
│   │   └── history_docs/
│   ├── faiss_index/
│   ├── model_cache/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── package.json
│   ├── vite.config.js
│   └── Dockerfile
├── docker-compose.yml
├── README.md
├── info.md
└── colab/
```

---

## 4. Working flow end to end

1. User opens the frontend website.
2. Frontend loads the chat page and connects to backend health checks.
3. User types a question.
4. Frontend sends the message to `/api/v1/stream-chat`.
5. Backend gets the session and conversation history.
6. RAG pipeline searches the local Indian history documents.
7. The most relevant document chunks are added to the prompt.
8. LLM generates a response from the prompt.
9. Response is streamed token by token to the browser.
10. The frontend displays the answer and keeps the session active.

---

## 5. What is really used in the working app

This project is working around these core parts:

- React frontend for chat UI
- FastAPI backend API
- Hugging Face LLM
- FAISS vector store
- Local Indian history text documents
- Session memory for chat history
- SSE streaming responses in the chat route

These are the actual parts that drive the product.

---

## 6. How to run the working part

### Backend
From the project root:

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend
From the project root:

```bash
cd frontend
npm install
npm run dev
```

Then open:

- Frontend: `http://localhost:5173`
- Backend docs: `http://localhost:8000/docs`

### Docker option
From the project root:

```bash
docker-compose up --build
```

This starts both frontend and backend containers.

---

## 7. Important notes

- The app depends on Hugging Face access and a working model download.
- The RAG system relies on the text files under `backend/data/history_docs/`.
- If the FAISS index is missing or outdated, the system rebuilds it automatically during initialization.
- The session manager stores history in memory only, so it is not permanent database storage.

---

## 8. Summary

This project is a small AI-powered Indian history chatbot with:

- a React UI,
- a FastAPI backend,
- a Hugging Face LLM,
- and a local RAG system using historical documents.

The real working architecture is:

User question -> frontend -> FastAPI -> RAG retrieval -> model generation -> streamed answer back to UI.
