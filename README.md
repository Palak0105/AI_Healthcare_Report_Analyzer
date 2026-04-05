# Clinical Lens — AI Healthcare Report Analyzer

Production-style full-stack app: upload PDF or image reports, run **OCR** when needed, build a **FAISS** vector index with **LangChain** and **pluggable embeddings** (**Hugging Face** local, **Ollama**, or optional **OpenAI**), then generate **summaries**, **structured insights**, **risk-style flags** (interpretive, not diagnostic), and **RAG-grounded Q&A**. By default the chat model uses **Groq** (free developer API via LangChain’s `ChatGroq`); you can switch to **Ollama** (fully local) or **OpenAI** (optional, paid).

**Disclaimer:** This software is for demonstration and education. It is **not** a medical device and does **not** provide diagnosis or treatment. Always consult a qualified clinician.

---

## Architecture

```mermaid
flowchart LR
  subgraph client [React + Tailwind]
    UI[Dashboard + Chat]
  end
  subgraph api [Flask API]
    U[/upload/]
    A[/analyze/]
    Q[/ask/]
  end
  subgraph pipeline [AI Pipeline]
    OCR[Tesseract / PyMuPDF]
    CH[Chunk + Embed]
    FAISS[(FAISS index)]
    LLM[Groq / Ollama / OpenAI]
  end
  UI --> U
  UI --> A
  UI --> Q
  U --> OCR
  OCR --> CH
  CH --> FAISS
  A --> FAISS
  A --> LLM
  Q --> FAISS
  Q --> LLM
```

| Layer | Responsibility |
|--------|----------------|
| **Document processor** | PyMuPDF text extraction; Tesseract + `pdf2image` for scanned PDFs; text cleanup |
| **Chunking** | `RecursiveCharacterTextSplitter` tuned for reports |
| **Embeddings + FAISS** | `openai`, `huggingface` (local), or `ollama` embeddings; inner-product index; **disk cache** under `backend/data/cache/embeddings/` |
| **Analyzer** | Retrieves top‑k chunks, then JSON-mode LLM output: summary, insights, risk flags, abnormal values, keywords, confidence |
| **Q&A** | Same index; retrieval scores exposed as a **confidence hint** |
| **Store** | In-memory `report_id → text` (swap for Redis + worker queue in multi-instance prod) |

---

## Folder structure

```
AI_HEalthcare_Report_Analyzer/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # Flask factory, CORS, limits
│   │   ├── config.py
│   │   ├── store.py             # In-memory report registry
│   │   ├── routes/              # /health, /upload, /analyze, /ask
│   │   └── services/            # OCR, FAISS, RAG, LLM, analyzer
│   ├── data/uploads/            # Uploaded files (gitignored)
│   ├── data/cache/embeddings/   # FAISS + pickle cache
│   ├── tests/                   # pytest sample tests
│   ├── Dockerfile
│   ├── requirements.txt         # includes langchain-groq + sentence-transformers (default stack)
│   ├── pytest.ini
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── api.ts
│   │   ├── App.tsx
│   │   └── components/
│   ├── Dockerfile + nginx.conf  # Static build + API proxy
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Prerequisites

- **Python 3.12+** (3.13 OK)
- **Node 20+**
- **Tesseract OCR** + **Poppler** (for scanned PDFs):
  - macOS: `brew install tesseract poppler`
  - Debian/Ubuntu: `apt install tesseract-ocr poppler-utils`
- **Default:** a **Groq API key** (free tier at [console.groq.com](https://console.groq.com)) — used only for chat; embeddings run **locally** via `sentence-transformers` (no Hugging Face account required).
- **Alternatives:** fully local **Ollama**, or optional **OpenAI** if you set `LLM_PROVIDER=openai` / `EMBEDDING_PROVIDER=openai`.

---

## Default stack: Groq + local embeddings (no OpenAI)

1. Create a key at **[Groq Console](https://console.groq.com)** (free developer tier).
2. In `backend/.env`:

   ```env
   LLM_PROVIDER=groq
   GROQ_API_KEY=gsk_...
   GROQ_MODEL=llama-3.1-8b-instant
   EMBEDDING_PROVIDER=huggingface
   HUGGINGFACE_EMBEDDING_MODEL=all-MiniLM-L6-v2
   ```

3. `pip install -r requirements.txt` (installs `langchain-groq` and `sentence-transformers`). The embedding model downloads on first use.

---

## Fully local (no Groq, no OpenAI)

You can run everything with **[Ollama](https://ollama.com)** on your machine (chat + embeddings) or mix **Ollama chat** with **Hugging Face** sentence-transformers for embeddings.

### Option A — Ollama for both chat and embeddings

1. Install Ollama and pull models:

   ```bash
   ollama pull llama3.2
   ollama pull nomic-embed-text
   ```

2. In `backend/.env`:

   ```env
   LLM_PROVIDER=ollama
   EMBEDDING_PROVIDER=ollama
   OLLAMA_BASE_URL=http://127.0.0.1:11434
   OLLAMA_MODEL=llama3.2
   OLLAMA_EMBED_MODEL=nomic-embed-text
   ```

   No `GROQ_API_KEY` or `OPENAI_API_KEY` needed.

### Option B — Ollama chat + Hugging Face embeddings (local files, first run downloads the model)

```env
LLM_PROVIDER=ollama
EMBEDDING_PROVIDER=huggingface
HUGGINGFACE_EMBEDDING_MODEL=all-MiniLM-L6-v2
```

Uses `sentence-transformers` from `requirements.txt`; CPU by default.

### Docker note

The default backend image talks to Ollama on the host via `OLLAMA_BASE_URL=http://host.docker.internal:11434` (macOS/Windows). On Linux, use your host IP or run Ollama in the same compose network and point `OLLAMA_BASE_URL` at that service.

---

## Local setup (recommended for development)

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env       # set GROQ_API_KEY (default) or use Ollama-only / OpenAI per comments
python run.py                 # http://127.0.0.1:5050 (avoids macOS AirPlay on 5000; override with PORT=)
```

Endpoints: `GET /health`, `POST /upload`, `POST /analyze`, `POST /ask`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev                   # http://127.0.0.1:5173
```

Vite proxies `/upload`, `/analyze`, `/ask`, `/health` to the Flask server.

**Optional API key (backend + UI):**

- Set `API_AUTH_KEY` in `backend/.env`.
- Set `VITE_API_KEY` in `frontend/.env` to the same value (sent as `X-API-Key`).

**Production build against a remote API:**

```bash
echo 'VITE_API_URL=https://api.example.com' > frontend/.env.production
npm run build
```

---

## Docker

From the repository root, set **`GROQ_API_KEY`** in `.env` for the default stack, or configure **Ollama** / **OpenAI** as documented above. For Groq inside Docker, pass the key via `.env`; embeddings still run inside the container (CPU).

```bash
cp .env.example .env
# Edit .env

docker compose up --build
```

- UI: **http://localhost:8080** (Nginx serves the SPA and proxies API routes to the backend)
- Direct API: **http://localhost:5000**

The backend container includes Tesseract and Poppler. Gunicorn runs with **one worker** so the in-memory report store stays consistent; scale horizontally with a shared store (e.g. Redis) and multiple workers.

---

## API contract (summary)

| Method | Path | Body | Response highlights |
|--------|------|------|---------------------|
| `POST` | `/upload` | `multipart/form-data` field `file` | `{ report_id, filename, char_count, preview }` |
| `POST` | `/analyze` | `{ "report_id": "..." }` | Structured JSON: summary, insights, risk_flags, abnormal_values, medical_keywords, confidence, disclaimer |
| `POST` | `/ask` | `{ "report_id": "...", "message": "..." }` | `{ answer, citations[], retrieval_confidence_hint }` |

---

## Sample tests

```bash
cd backend
source .venv/bin/activate
pytest -q
```

Tests cover health, upload validation, and analyze behavior when OpenAI or Groq keys are missing (no live LLM calls).

---

## Advanced features implemented

- Abnormal / notable value highlighting (LLM + light regex heuristics)
- Structured JSON insights from the model
- Medical keyword extraction
- Model-reported **confidence** on analysis; retrieval-based **confidence hint** on Q&A
- **Embedding / FAISS disk cache** keyed by content hash
- Optional **`X-API-Key`** authentication

---

## Production hardening checklist

- Replace in-memory `store` with Redis or a database and sticky sessions or signed tokens
- HTTPS everywhere; secrets in a vault (not only `.env`)
- Rate limiting, virus scanning on uploads, PII retention policy
- Human review for any clinical use; comply with HIPAA/GDPR as applicable
- Swap to dedicated inference stack (batch jobs, queues) for heavy OCR/embedding loads

---

## License

MIT — use for portfolio and learning; not for clinical decision-making without proper validation and compliance.
