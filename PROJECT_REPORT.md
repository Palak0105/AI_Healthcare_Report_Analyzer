# Clinical Lens — AI Healthcare Report Analyzer  
## Detailed Project Report

**Document type:** Technical project report  
**Product name:** Clinical Lens  
**Stack:** Python (Flask), LangChain, FAISS, React (Vite), Tailwind CSS  

---

## 1. Executive Summary

**Clinical Lens** is a full-stack web application that helps users upload medical documents (PDFs and images), extract text (including via OCR for scans), and interact with an AI pipeline that produces **summaries**, **structured insights**, **interpretive risk-style flags** (not clinical diagnoses), and **retrieval-augmented (RAG) question answering** grounded in the uploaded document.

The system is designed as a **production-style reference implementation**: modular backend services, environment-based configuration, optional Docker deployment, automated tests, and a modern responsive UI. It explicitly frames outputs as **educational and assistive**, not as a regulated medical device.

**Default AI configuration:** chat via **Groq** (LangChain `ChatGroq`, developer-friendly API) and **local embeddings** via Hugging Face **sentence-transformers** (e.g. `all-MiniLM-L6-v2`) with **no paid OpenAI dependency**. Alternatives include **Ollama** (fully local) and optional **OpenAI** for users who opt in.

---

## 2. Problem Statement & Objectives

### 2.1 Problem

Patients and caregivers often receive **lab reports, discharge summaries, and imaging text reports** in PDF or image form. These documents are dense, use medical terminology, and may contain values that are hard to interpret without context. There is a need for tools that:

- Make document content **searchable and understandable** in plain language.  
- Support **question-driven exploration** (“What was my LDL?”) with answers **anchored to the document** (RAG), reducing unsupported hallucinations.  
- Remain **transparent about limitations** and avoid presenting software output as diagnosis or treatment advice.

### 2.2 Objectives

| Objective | Description |
|-----------|-------------|
| **Ingestion** | Accept PDF and common image formats; extract text from digital PDFs and from scans using OCR. |
| **RAG** | Chunk text, embed, index in FAISS, retrieve relevant passages for analysis and Q&A. |
| **Structured analysis** | Emit JSON-oriented fields: summary, key insights, risk flags, abnormal/notable values, keywords, confidence, disclaimer. |
| **Usability** | Provide a polished web UI: drag-and-drop upload, preview, analysis cards, chat-style Q&A. |
| **Operability** | Support local development, environment-based secrets, Docker, logging, and basic automated tests. |

### 2.3 Non-Goals (Explicit)

- The system does **not** provide **diagnosis**, **prescription**, or **definitive medical advice**.  
- It is **not** validated for clinical decision support under HIPAA, FDA SaMD, or equivalent frameworks unless separately engineered and certified.

---

## 3. Stakeholders & Use Cases

### 3.1 Primary stakeholders

- **End users:** Individuals reviewing their own reports for understanding (educational context).  
- **Developers / students:** Learners demonstrating full-stack + LLM + RAG skills.  
- **Technical reviewers:** Recruiters or engineers evaluating system design and code quality.

### 3.2 Core use cases

1. **Upload** a report and receive a **text preview** and stable **`report_id`**.  
2. **Analyze** the report to obtain **summary cards** and **structured JSON-style fields** in the UI.  
3. **Ask questions** about the document; receive answers with **retrieval-based confidence hints** and citation metadata (chunk indices / scores).  
4. **Operate** without OpenAI by default (Groq + local embeddings), or switch to **fully local** Ollama.

---

## 4. System Architecture

### 4.1 High-level architecture

The application follows a **three-tier pattern**:

1. **Presentation layer:** Single-page application (React + Vite + Tailwind + Framer Motion).  
2. **Application layer:** Flask REST API with CORS, upload size limits, and blueprint-based routes.  
3. **AI / data layer:** Document processing, embedding generation, FAISS vector search, LLM invocation via LangChain abstractions.

```mermaid
flowchart TB
  subgraph Client
    UI[React SPA]
  end
  subgraph API[Flask API]
    U[POST /upload]
    A[POST /analyze]
    Q[POST /ask]
    H[GET /health]
  end
  subgraph AI[AI pipeline]
    DP[Document processor]
    CH[Text chunking]
    E[Embeddings]
    F[(FAISS index)]
    L[LLM Chat]
  end
  subgraph Data[Ephemeral storage]
    MEM[(In-memory report store)]
    DISK[Upload files + embedding cache]
  end
  UI --> U & A & Q & H
  U --> DP
  DP --> MEM
  A --> F
  A --> L
  Q --> F
  Q --> L
  CH --> E --> F
  DP --> DISK
  F --> DISK
```

### 4.2 Request lifecycle (conceptual)

**Upload:** file → validate extension and size → persist to disk → extract text (PyMuPDF and/or Tesseract) → normalize text → store `{ report_id, full_text, metadata }` in an in-memory registry → return preview.

**Analyze:** resolve `report_id` → build or load FAISS index (with disk cache keyed by content hash and embedding model id) → retrieve top-*k* chunks with a retrieval-oriented query → call LLM with a **JSON-oriented** prompt (Groq/OpenAI JSON mode when supported; fallback parsing for robustness) → merge optional **regex heuristics** for notable patterns → return structured payload.

**Ask:** resolve `report_id` → same index → retrieve chunks for the **user question** → LLM answers with instructions to stay grounded in context → return answer + chunk scores as a **retrieval confidence hint**.

---

## 5. Technology Stack

### 5.1 Backend

| Component | Technology | Role |
|-----------|------------|------|
| Runtime | Python 3.12+ | Core services |
| Web framework | Flask 3 | HTTP API, error handlers |
| CORS | flask-cors | Browser dev / SPA integration |
| LLM orchestration | LangChain (core, community, text-splitters) | Chains, messages, community integrations |
| Chat models | `langchain-groq` (default), `langchain-openai`, `langchain_community` (Ollama) | Pluggable LLM |
| Vector search | faiss-cpu | Similarity search over embeddings |
| PDF | PyMuPDF (fitz) | Native text extraction |
| OCR | pytesseract, pdf2image, Pillow | Scanned PDFs and images |
| Embeddings | sentence-transformers + `HuggingFaceEmbeddings`, or Ollama/OpenAI | Vectorization |
| Config | python-dotenv | Environment-driven configuration |
| Tests | pytest, pytest-flask | Automated checks |
| Production server | gunicorn (Dockerfile) | WSGI serving |

### 5.2 Frontend

| Component | Technology | Role |
|-----------|------------|------|
| Build tool | Vite 8 | Fast dev and production builds |
| UI library | React 19 | Component model |
| Styling | Tailwind CSS v4 | Utility-first layout and theme |
| Motion | Framer Motion | Transitions and polish |
| File UX | react-dropzone | Drag-and-drop uploads |
| Icons | lucide-react | Consistent iconography |
| API | Native `fetch` in `api.ts` | Typed client; optional `X-API-Key` |

### 5.3 DevOps

- **Dockerfile** (backend): Python slim image + Tesseract + Poppler + gunicorn.  
- **Dockerfile** (frontend): multi-stage Node build + **nginx** with reverse proxy rules for API paths.  
- **docker-compose.yml:** orchestrates frontend and backend; passes environment variables for providers and keys.

---

## 6. Detailed Module Design (Backend)

### 6.1 Configuration (`app/config.py`)

Central **typed configuration** from environment variables:

- **LLM:** `LLM_PROVIDER` ∈ {`groq`, `ollama`, `openai`}; Groq/OpenAI keys and model names; Ollama base URL and model.  
- **Embeddings:** `EMBEDDING_PROVIDER` ∈ {`huggingface`, `ollama`, `openai`}; model names; **embedding cache id** string for FAISS cache invalidation.  
- **Pipeline:** chunk size, overlap, RAG top-*k*, max upload size, OCR behavior, CORS origins.  
- **Readiness:** `ai_pipeline_ready()` validates key presence and optional dependency availability (e.g. `sentence_transformers` when using Hugging Face embeddings).

### 6.2 Document processing (`app/services/document_processor.py`)

- **Images:** load with Pillow, OCR via Tesseract.  
- **PDFs:** attempt **PyMuPDF** text extraction; if content is sparse or low alphabetic ratio (heuristic for scans), optionally rasterize pages (`pdf2image`) and OCR.  
- **Resilience:** invalid/corrupt PDF open failures are handled gracefully where possible.  
- **Post-processing:** whitespace normalization, control character stripping.

### 6.3 Chunking & FAISS (`app/services/faiss_store.py`)

- **Splitting:** `RecursiveCharacterTextSplitter` with separators tuned for prose and line breaks.  
- **Vectors:** L2-normalized embedding vectors; **inner product** (`IndexFlatIP`) as cosine similarity proxy.  
- **Persistence:** `embedding_cache` writes FAISS index + pickled `Document` list; filenames derived from **SHA-256** of `(embedding_cache_id || text)` to avoid stale reuse across model changes.

### 6.4 Embeddings factory (`app/services/embeddings_factory.py`)

Single entry point **`get_embeddings(config)`** returning a LangChain-compatible embeddings class:

- **Hugging Face:** local `sentence-transformers` model (default `all-MiniLM-L6-v2`), normalized embeddings.  
- **Ollama:** `OllamaEmbeddings` for local embedding models.  
- **OpenAI:** `OpenAIEmbeddings` when explicitly selected.

### 6.5 LLM client (`app/services/llm_client.py`)

- **Safety prefix:** every system prompt reinforces non-diagnostic, educational use.  
- **`invoke_text`:** general Q&A over RAG context.  
- **`invoke_json`:** structured analysis; **Groq** attempts JSON `response_format` first, then **falls back** without it and parses JSON heuristically from the reply.  
- **`_parse_json_loose`:** tolerates markdown fences and embedded JSON substrings.

### 6.6 Analyzer (`app/services/analyzer.py`)

- Orchestrates **retrieval** + **LLM JSON extraction** of: summary, insights, risk flags, abnormal values, keywords, confidence, disclaimer.  
- Appends **lightweight regex hints** for common “high/low/abnormal” patterns as supplementary signals (clearly labeled in payload where applicable).  
- Exposes **`rag_chunks_used`** for transparency.

### 6.7 Session store (`app/store.py`)

- **In-memory** dictionary keyed by `report_id` (thread-safe lock).  
- **Production note:** not suitable for multi-worker horizontal scale without a shared store (Redis, database, object store + session tokens).

### 6.8 HTTP API (`app/routes/`)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Liveness / identification |
| `/upload` | POST | Multipart file upload |
| `/analyze` | POST | JSON body `{ "report_id" }` |
| `/ask` | POST | JSON body `{ "report_id", "message" }` |

Optional **`X-API-Key`** when `API_AUTH_KEY` is set.

---

## 7. Frontend Design

### 7.1 UX pillars

- **Clinical-adjacent SaaS aesthetic:** dark theme, gradient accents, glass-style panels, clear hierarchy.  
- **Progressive disclosure:** preview before analysis; analysis cards after run.  
- **Chat affordances:** message list, loading state, optional retrieval alignment percentage.  
- **Accessibility considerations:** readable contrast, responsive grid, keyboard-friendly inputs.

### 7.2 Key components

- **`UploadZone`:** react-dropzone, drag state, busy spinner.  
- **`AnalysisCards`:** Framer Motion staggered entrance; sections for summary, insights, risks, abnormal values, keywords.  
- **`ChatPanel`:** scroll-to-latest, send on Enter, error surfacing from API.  
- **`api.ts`:** centralizes base URL (`VITE_API_URL`), optional API key header, and response typing.

### 7.3 Development vs production

- **Vite dev server** proxies API routes to the Flask port (default **5050** in dev to avoid macOS AirPlay conflicts on 5000).  
- **Production nginx** proxies same paths to the backend service inside Docker Compose.

---

## 8. Data & Security Considerations

### 8.1 Data handling

- Uploaded files live under **`backend/data/uploads/`** (typically gitignored).  
- Embedding caches under **`backend/data/cache/embeddings/`**.  
- **PII / PHI:** any real deployment must define retention, encryption at rest, access control, and audit policies; this repository is a **template**, not a compliance-certified system.

### 8.2 Secrets

- **Groq / OpenAI keys** belong only in **environment** or secret managers—never committed.  
- Optional **`API_AUTH_KEY`** for lightweight protection of a demo deployment.

### 8.3 Safety & ethics

- Prompts instruct the model to **refuse diagnostic or prescribing requests** and to **redirect to clinicians**.  
- UI copy reinforces that the tool is **not a medical device**.  
- **Risk flags** are **interpretive extractions** from text, not validated clinical alerts.

---

## 9. Testing & Quality Assurance

### 9.1 Automated tests (`backend/tests/`)

- **Health endpoint** smoke test.  
- **Upload validation** (missing file, successful upload with **monkeypatched** text extraction to avoid binary PDF dependencies in CI).  
- **Analyze** returns **503** when OpenAI is selected but key missing; **503** when Groq is selected but key missing.  
- **Config** tests for `ai_pipeline_ready()` under Ollama + Hugging Face and Groq missing key.  
- **Pytest** configured to **filter** noisy third-party SWIG deprecation warnings from PyMuPDF.

### 9.2 Manual / integration verification

Recommended manual script:

1. Start backend and frontend.  
2. Upload a sample lab PDF.  
3. Run analysis; confirm JSON fields populate.  
4. Ask a factoid question answerable from text; confirm answer and non-trivial retrieval score.

---

## 10. Deployment Models

| Model | Description |
|-------|-------------|
| **Local dev** | `python run.py` + `npm run dev`; `.env` in `backend/`. |
| **Docker Compose** | Build images; set `GROQ_API_KEY` (or other providers); frontend on port **8080**, API exposed on **5000** per compose file. |
| **Cloud (future)** | Replace in-memory store, add HTTPS, secrets manager, autoscaling workers, queue for heavy OCR. |

---

## 11. Limitations & Known Constraints

1. **In-memory sessions** are lost on process restart and do not span multiple Gunicorn workers without redesign.  
2. **OCR quality** depends on scan resolution, skew, and language; multilingual reports may need extra Tesseract language packs.  
3. **LLM outputs** can still be incorrect or incomplete; RAG reduces but does not eliminate errors.  
4. **Embedding model size** (sentence-transformers) implies CPU/GPU and disk tradeoffs on first download.  
5. **Regulatory:** not cleared as a medical device; not a substitute for professional care.

---

## 12. Future Enhancements

- **Persistent sessions:** Redis or PostgreSQL for `report_id` → document text and user metadata.  
- **Async jobs:** Celery/RQ for large PDF OCR and embedding builds with progress webhooks.  
- **Multi-user auth:** OAuth2 / JWT, organization-scoped reports.  
- **Audit trail:** log prompts/outputs with consent and redaction policies.  
- **Evaluation suite:** gold Q&A sets per report type; measure retrieval precision and answer faithfulness.  
- **Additional providers:** Gemini, Mistral API, Azure OpenAI behind the same factory pattern.

---

## 13. Conclusion

**Clinical Lens** demonstrates an **end-to-end AI application** spanning **document AI**, **vector search**, **LangChain-based LLM integration**, and a **modern React frontend**. The architecture prioritizes **modularity**, **provider flexibility** (Groq, Ollama, OpenAI), **transparent RAG grounding**, and **explicit medical-disclaimer boundaries**. It is well suited as a **portfolio piece**, **teaching lab**, or **starting point** for a hardened, compliance-reviewed healthcare document product.

---

## 14. References (Conceptual)

- LangChain documentation: integrations for Groq, OpenAI, Ollama, FAISS, text splitters.  
- FAISS: similarity search library (Facebook AI Research).  
- Groq Cloud API: developer documentation and model cards.  
- Tesseract OCR: open-source OCR engine.  
- PyMuPDF: PDF processing library.

---

*End of report.*
