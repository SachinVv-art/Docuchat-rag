# DocuChat AI 🚀

DocuChat AI is a fully free, premium RAG-based AI PDF assistant designed for students and professionals. Users can upload PDFs, perform document operations (merge, split, compress, OCR), and chat with their documents through a high-performance Retrieval-Augmented Generation (RAG) pipeline powered by Groq and FAISS.

This project is a clone of **pdfassistant.ai**.

---

## 🏗️ Architecture & Stack

DocuChat AI is built on a modern, decoupled microservices architecture designed to run locally using Docker Compose.

```mermaid
graph TD
    Client[Next.js Frontend: Port 3000] -->|HTTP / SSE| Django[Django Backend: Port 8000]
    Django -->|Store Metadata| PG[(PostgreSQL DB)]
    Django -->|Trigger Processing| Redis[Redis Message Broker]
    Redis -->|Consume Tasks| Celery[Celery Worker]
    Celery -->|Extract & Vectorize| FAISS[(FAISS Vector Store)]
    Celery -->|Store Vectors| FAISS
    Celery -->|OCR Scanned PDFs| Tesseract[Tesseract OCR]
    Django -->|Query Index| FAISS
    Django -->|RAG Stream| Groq[Groq API Cloud]
```

### Technical Stack
*   **Frontend**: Next.js 14 (App Router), TypeScript, Framer Motion, TailwindCSS, Zustand
*   **Backend**: Django 5.2, Django REST Framework, SimpleJWT
*   **Vector Database**: FAISS (Local CPU edition)
*   **Embeddings**: `sentence-transformers` (all-MiniLM-L6-v2)
*   **LLM Engine**: Groq Cloud SDK (Llama 3.1 & 3.3 models)
*   **Task Queue**: Celery & Redis
*   **Database**: PostgreSQL 16
*   **Containerization**: Docker & Docker Compose

---

## ✨ Key Features

1.  **PDF Chat (RAG)**: Ask questions and get answers grounded strictly in your document context (no general knowledge hallucinations). Every answer provides page-level citations (e.g. *Page 3*).
2.  **Document Summarization**: Batch-summarize large PDFs without exceeding API rate limits.
3.  **PDF Tooling**:
    *   **Merge**: Combine multiple PDFs into a single file.
    *   **Split**: Extract specific page ranges from a PDF.
    *   **Compress**: Optimize PDF size for easy sharing.
    *   **OCR**: Convert scanned image-only PDFs into queryable text documents.
4.  **Security & Limits**: JWT Token authentication, 50MB PDF size limit, and 50 messages/month rate-limiting for the Free tier.
5.  **Robust Backend Pipelines**:
    *   **Watchdog Service**: Rescues or flags documents stuck in a processing state.
    *   **Cleanup Service**: Automatically deletes generated PDF operation results after 24 hours.

---

## 📂 Directory Structure

```text
├── backend/                   # Django REST Framework backend
│   ├── apps/                  # Django apps (accounts, chat, documents, pdf_tools)
│   ├── config/                # Main configuration settings, WSGI, Celery setups
│   ├── media/                 # Local directory for file storage (media/uploads, media/faiss_indices)
│   ├── services/              # Core business logic (ai/rag_engine, processing pipelines)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                  # Next.js 14 web application
│   ├── src/                   # Source directory (components, pages, hooks, state)
│   │   ├── app/               # App router pages (auth, chat, dashboard, tools)
│   │   └── components/        # Reusable UI components (chat, layout, tools)
│   ├── Dockerfile
│   └── package.json
└── docker-compose.yml         # Local orchestration file for all services
```

---

## 🚀 Getting Started

### Prerequisites
Make sure you have the following installed on your machine:
*   [Docker](https://www.docker.com/products/docker-desktop/) (and Docker Compose)
*   A Groq API Key (get one for free at [Groq Console](https://console.groq.com/))

### Running with Docker Compose (Recommended)

1.  **Clone the Repository**:
    ```bash
    git clone https://github.com/SachinVv-art/Docuchat-rag.git
    cd Docuchat-rag
    ```

2.  **Configure Environment Variables**:
    Create a `.env` file in the root directory:
    ```env
    GROQ_API_KEY=your_groq_api_key_here
    ```

3.  **Build and Start the Services**:
    ```bash
    # Start the backend, database, redis, and celery workers
    docker-compose up --build -d
    ```

4.  **Start the Frontend**:
    By default, the frontend is in a Docker profile to allow quick backend-only testing. To bring up the frontend alongside the backend:
    ```bash
    docker-compose --profile frontend up -d
    ```

5.  **Access the Application**:
    *   Frontend UI: [http://localhost:3000](http://localhost:3000)
    *   Backend API: [http://localhost:8000](http://localhost:8000)
    *   Django Admin: [http://localhost:8000/admin](http://localhost:8000/admin)

---

## 🛠️ Manual Developer Setup

If you prefer to run services locally outside of Docker (for debugging or faster hot-reloading):

### 1. Backend Setup
1.  Navigate to the backend directory:
    ```bash
    cd backend
    ```
2.  Create and activate a virtual environment:
    ```bash
    python -m venv venv
    # Windows:
    venv\Scripts\activate
    # macOS/Linux:
    source venv/bin/activate
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Configure `.env` in `backend/`:
    ```env
    DEBUG=True
    SECRET_KEY=dev-secret-key-1234
    DATABASE_URL=postgres://docuchat_user:docuchat_secret_2026@localhost:5432/docuchat
    REDIS_URL=redis://localhost:6379/0
    GROQ_API_KEY=your_groq_api_key_here
    ```
5.  Run migrations & start the development server:
    ```bash
    python manage.py migrate
    python manage.py runserver
    ```

### 2. Frontend Setup
1.  Navigate to the frontend directory:
    ```bash
    cd ../frontend
    ```
2.  Install packages:
    ```bash
    npm install
    ```
3.  Configure `.env.local` in `frontend/`:
    ```env
    NEXT_PUBLIC_API_URL=http://localhost:8000
    ```
4.  Start development server:
    ```bash
    npm run dev
    ```

---

## 🤝 Collaboration Workflow

To maintain a clean and stable main codebase, please follow this team workflow:

### 1. Branching Policy
Never commit directly to the `main` branch. Create a feature branch for your specific task:
```bash
# Pull the latest changes
git checkout main
git pull origin main

# Create a new feature branch
git checkout -b feature/your-feature-name
```
*Branch Naming Convention:*
*   `feature/` for new features (e.g. `feature/ocr-pipeline`)
*   `bugfix/` for resolving issues (e.g. `bugfix/jwt-expiration`)
*   `docs/` for writing documentation (e.g. `docs/api-guide`)

### 2. Pull Requests
Once you have finished implementing, committed, and pushed your changes:
1.  Push your branch to GitHub:
    ```bash
    git push origin feature/your-feature-name
    ```
2.  Go to the repository on GitHub and open a **Pull Request (PR)** against the `main` branch.
3.  Fill out the PR template, detailing what has been changed and how it can be tested.
4.  Assign at least one teammate to review your changes.
5.  Once approved and the build passes, merge the PR into `main`.

### 3. Coding Style & Rules
*   Refer to `gemini.md` in the root of the workspace for project identities, strict behavioral rules (e.g., Document Isolation, Grounding answers, Rate Limiting), and style guidelines.
*   Format Python files using PEP 8 standards.
*   Ensure Next.js components follow custom color guidelines (e.g., Coral red `#E5533C` as primary, Dark navy `#0A0E1A` as background).
