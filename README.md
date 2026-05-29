# 🏛️ Llama Indian History Chatbot

<div align="center">
  <img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React" />
  <img src="https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white" alt="TailwindCSS" />
  <img src="https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi" alt="FastAPI" />
  <img src="https://img.shields.io/badge/HuggingFace-FFCC00?style=for-the-badge&logo=huggingface&logoColor=black" alt="HuggingFace" />
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <br/>
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Google_Colab-F9AB00?style=for-the-badge&logo=google-colab&logoColor=white" alt="Colab" />
</div>

<br/>

<p align="center">
  <b>Explore Indian History with AI</b> — A production-quality chatbot powered by fine-tuned Llama AI + RAG technology.
</p>

<p align="center">
  <a href="#-features">Features</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-project-structure">Structure</a> •
  <a href="#-frontend-setup">Frontend</a> •
  <a href="#-backend-setup">Backend</a> •
  <a href="#-colab-setup">Colab</a> •
  <a href="#-api-usage">API</a> •
  <a href="#-docker">Docker</a>
</p>

---

## ✨ Features

- **🤖 AI-Powered Chat** — Fine-tuned Llama model on Indian history
- **📚 RAG System** — Retrieval-Augmented Generation with FAISS vector search
- **⚡ Streaming Responses** — Real-time token generation with typing animation
- **🎨 Premium UI** — Glassmorphism, gradients, dark mode, responsive design
- **📝 Markdown Support** — Full markdown rendering with code highlighting
- **💬 Session Memory** — Persistent conversation history across sessions
- **📄 Source Citations** — RAG-based answers with document references
- **📱 Responsive Design** — Mobile-first, works on all devices
- **🐳 Docker Support** — One-command deployment
- **📓 Colab Notebook** — Ready-to-run Google Colab setup

### Historical Topics Covered

| Era | Topics |
|-----|--------|
| 🏛️ Ancient India | Indus Valley, Vedic Period, Buddhism, Jainism |
| 👑 Maurya Empire | Chandragupta, Ashoka, Kalinga War, Arthashastra |
| 🕌 Mughal Empire | Babur, Akbar, Shah Jahan, Taj Mahal, Aurangzeb |
| ⚔️ Medieval India | Chola, Vijayanagara, Delhi Sultanate, Marathas |
| 🕊️ Freedom Struggle | 1857 Rebellion, Gandhi, Quit India, Subhas Bose |
| 📜 Modern India | British Raj, Partition, Constitution, Republic |

---

## 🚀 Quick Start

### Prerequisites

- Node.js 18+ and npm
- Python 3.10+
- Hugging Face account with API token
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/llama-indian-history-chatbot.git
cd llama-indian-history-chatbot
```

---

## 🖥️ Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Set up environment
cp .env.example .env
# Edit .env if needed (default API URL works with local backend)

# Start development server
npm run dev
```

The frontend will be available at **http://localhost:5173**

### Build for Production

```bash
npm run build
npm run preview
```

---

## 🖧 Backend Setup

### 1. Set Up Python Environment

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy environment file
cp .env.example .env

# Edit .env with your settings
# IMPORTANT: Set your Hugging Face token
```

Edit `.env`:
```env
HF_MODEL_NAME=Sumit67/llama-indian-history-v2
HF_TOKEN=your_huggingface_token_here
HOST=0.0.0.0
PORT=8000
```

### 3. Build FAISS Index

```bash
python -c "
from app.rag.pipeline import RAGPipeline
rag = RAGPipeline()
rag.initialize(force_rebuild=True)
print('✅ Index built successfully!')
"
```

### 4. Start the Backend

```bash
# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at **http://localhost:8000**

- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/v1/health

---

## 🤗 Hugging Face Token Setup

1. Create an account at [huggingface.co](https://huggingface.co)
2. Go to [Settings → Access Tokens](https://huggingface.co/settings/tokens)
3. Click **"New token"**
4. Select **"Read"** permissions
5. Copy the token and add it to your `.env` file:
   ```
   HF_TOKEN=hf_your_token_here
   ```
6. Ensure you have access to the model: [Sumit67/llama-indian-history-v2](https://huggingface.co/Sumit67/llama-indian-history-v2)

---

## 📓 Colab Setup

Run the chatbot backend entirely in Google Colab (CPU):

1. Open the notebook:
   ```
   colab/colab_setup.ipynb
   ```

2. Upload to [Google Colab](https://colab.research.google.com)

3. Run cells in order:
   - Install dependencies
   - Set Hugging Face token
   - Clone repository
   - Build FAISS index
   - Test model inference
   - Start server with ngrok tunnel

4. Use the ngrok URL to connect the frontend

---

## 📖 API Usage

### Chat Completion

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me about Ashoka the Great",
    "session_id": null,
    "max_tokens": 512,
    "temperature": 0.7,
    "use_rag": true
  }'
```

### Streaming Chat

```javascript
// JavaScript Example
const response = await fetch('http://localhost:8000/api/v1/stream-chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: "What was the Indus Valley Civilization?",
    use_rag: true,
  }),
});

const reader = response.body.getReader();
// Process stream chunks...
```

### Health Check

```bash
curl http://localhost:8000/api/v1/health
```

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/chat` | Non-streaming chat |
| POST | `/api/v1/stream-chat` | Streaming chat (SSE) |
| GET | `/api/v1/health` | Health check |
| GET | `/api/v1/health/model` | Model status |
| GET | `/api/v1/health/rag` | RAG status |
| POST | `/api/v1/upload-docs` | Upload documents |
| POST | `/api/v1/rebuild-index` | Rebuild FAISS index |
| GET | `/api/v1/sessions` | List sessions |
| GET | `/api/v1/sessions/{id}` | Get session |
| DELETE | `/api/v1/sessions/{id}` | Delete session |

---

## 🐳 Docker

### Using Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Manual Docker Build

```bash
# Build backend
cd backend
docker build -t llama-history-backend .

# Build frontend
cd ../frontend
docker build -t llama-history-frontend .

# Run containers
docker run -d -p 8000:8000 --name backend llama-history-backend
docker run -d -p 5173:5173 --name frontend llama-history-frontend
```

---

## 📁 Project Structure

```
llama-indian-history-chatbot/
├── frontend/                    # React + Vite + TailwindCSS
│   ├── public/
│   │   ├── video/              # Hero background video
│   │   └── vite.svg            # Favicon
│   ├── src/
│   │   ├── components/
│   │   │   ├── ui/             # Reusable UI components
│   │   │   │   ├── Button.jsx
│   │   │   │   └── LoadingSkeleton.jsx
│   │   │   ├── layout/         # Layout components
│   │   │   │   ├── Navbar.jsx
│   │   │   │   └── Footer.jsx
│   │   │   ├── landing/        # Landing page components
│   │   │   │   ├── HeroSection.jsx
│   │   │   │   └── FeaturesSection.jsx
│   │   │   └── chat/           # Chat components
│   │   │       ├── ChatSidebar.jsx
│   │   │       ├── ChatMessage.jsx
│   │   │       ├── ChatInput.jsx
│   │   │       └── TypingIndicator.jsx
│   │   ├── pages/
│   │   │   ├── LandingPage.jsx
│   │   │   └── ChatPage.jsx
│   │   ├── services/
│   │   │   └── api.js          # API service layer
│   │   ├── hooks/
│   │   │   └── useChat.js      # Chat hook
│   │   ├── context/
│   │   │   └── ChatContext.jsx  # State management
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css           # Global styles
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── Dockerfile
│   └── nginx.conf
├── backend/                     # FastAPI + Hugging Face
│   ├── app/
│   │   ├── main.py             # FastAPI application
│   │   ├── config.py           # Configuration
│   │   ├── models/
│   │   │   └── llm.py          # Model loading & inference
│   │   ├── rag/
│   │   │   ├── embeddings.py   # Sentence embeddings
│   │   │   ├── retriever.py    # FAISS vector store
│   │   │   └── pipeline.py     # RAG pipeline
│   │   ├── routes/
│   │   │   ├── chat.py         # Chat endpoints
│   │   │   └── health.py       # Health endpoints
│   │   └── utils/
│   │       └── memory.py       # Session management
│   ├── data/
│   │   └── history_docs/       # RAG knowledge base
│   │       ├── ancient_india.txt
│   │       ├── mughal_empire.txt
│   │       ├── maurya_empire.txt
│   │       ├── freedom_struggle.txt
│   │       ├── gandhi.txt
│   │       ├── ashoka.txt
│   │       ├── shivaji.txt
│   │       └── british_rule.txt
│   ├── faiss_index/            # Vector index directory
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── colab/
│   └── colab_setup.ipynb       # Google Colab notebook
├── docker-compose.yml          # Multi-service deployment
├── .gitignore
└── README.md
```

---

## 🖼️ Screenshots

*Screenshots coming soon — Run the project locally to see the UI!*

**Landing Page:** Full-screen hero with gradient effects, floating orbs, and animated text.
**Chat Interface:** Claude/Perplexity-inspired design with sidebar, streaming responses, and markdown rendering.
**Features Section:** 8 feature cards with glassmorphism and hover effects.

---

## 🛠️ Tech Stack

### Frontend
- **React 18** — UI library
- **Vite 5** — Build tool
- **TailwindCSS 3** — Utility-first CSS
- **Framer Motion** — Animations
- **React Router** — Routing
- **Axios** — HTTP client
- **React Markdown** — Markdown rendering
- **React Syntax Highlighter** — Code blocks
- **Lucide Icons** — Icon library

### Backend
- **FastAPI** — Web framework
- **Hugging Face Transformers** — LLM inference
- **LangChain** — RAG framework
- **FAISS** — Vector similarity search
- **Sentence Transformers** — Embeddings
- **Uvicorn** — ASGI server

### Infrastructure
- **Docker** — Containerization
- **Docker Compose** — Multi-service orchestration
- **Nginx** — Reverse proxy
- **Google Colab** — Cloud runtime

---

## 📝 License

MIT License — Free to use, modify, and distribute.

## 🙏 Acknowledgments

- [Sumit67/llama-indian-history-v2](https://huggingface.co/Sumit67/llama-indian-history-v2) — Fine-tuned Llama model
- [LangChain](https://www.langchain.com/) — RAG framework
- [FAISS](https://faiss.ai/) — Vector similarity search
- All contributors and history enthusiasts

---

<div align="center">
  Made with ❤️ for Indian History Enthusiasts
</div>
#   I t i h a a s A I  
 