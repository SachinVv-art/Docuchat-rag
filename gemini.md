# gemini.md — DocuChat AI Source of Truth
Version: 1.0.0
Last Updated: 2026-05-17T16:39:00+05:30
Status: BLUEPRINT APPROVED

## Project Identity
Name: DocuChat AI
Type: RAG-based AI PDF Assistant
Clone Target: pdfassistant.ai
Stack: Next.js 14 + Django 5.2 + FAISS + Groq + sentence-transformers
Cost: $0/month (fully free stack)

## Discovery Answers (Defaults Applied)

### Q1. Users
- Primary users: Students & professionals
- Technical level: Semi-technical
- Expected DAU at launch: ~100

### Q2. Documents
- Max PDF file size: 50MB
- Free tier: 10 PDFs / Pro: unlimited
- Retention: Permanent (user can delete manually)
- Multi-language: No (English only for v1)

### Q3. AI Behavior
- LLM Provider: Groq (free, fast, cloud)
- Answer source: DOCUMENT ONLY — no general knowledge
- When not found: "I couldn't find that information in this document."
- Chat history: Persists across sessions

### Q4. PDF Operations (v1)
- [x] Chat with PDF (RAG Q&A) — CRITICAL
- [x] Summarize — CRITICAL
- [x] Merge / Split — HIGH
- [x] Compress — HIGH
- [x] OCR (scanned PDFs) — MEDIUM
- [ ] Convert to Word/Excel — v2
- [ ] Encrypt / Decrypt — v2
- [ ] Watermark — v2
- [ ] Batch Processing — v2
- [ ] Workflows — v2

### Q5. Business Rules
- Free tier: 50 messages/month
- Free tier storage: 100MB
- Monetization: No Stripe in v1
- Downloadable outputs: Yes

### Q6. Infrastructure
- Hosting: Local development (Docker Compose)
- Database: Local PostgreSQL (Docker)
- File storage: Local disk (media/ directory)
- Timeline: Phase-by-phase incremental

## Current Phase
Phase: TRIGGER-01 — PROJECT INIT
Blocked By: Nothing

## Behavioral Rules

RULE-001: DOCUMENT ISOLATION
  A user can NEVER access another user's document.
  Every DB query MUST filter by user_id.
  Violation = immediate 403.

RULE-002: PROCESSING GATE
  Chat endpoint MUST reject requests if document.status != 'READY'.
  Never attempt RAG on a document still processing.

RULE-003: ANSWER GROUNDING
  LLM MUST only answer from retrieved chunks.
  If no relevant chunk found (score < 0.3), return:
  "I couldn't find that information in this document."
  Never hallucinate from general knowledge.

RULE-004: CHUNK SOURCE CITATION
  Every AI response MUST include source page numbers.
  Format: (Page 3) or (Pages 3, 7)
  Non-negotiable — never omit sources.

RULE-005: RATE LIMITING
  Free tier: 50 messages/month hard cap.
  Groq API: 30 req/min — implement exponential backoff.
  File upload: 50MB hard limit — reject before processing.

RULE-006: SELF-HEALING PROCESSING
  If document processing fails:
    1. Set status = ERROR
    2. Save error_message to DB
    3. Allow user to retry
    4. Never leave status = PROCESSING permanently
  Watchdog: any document stuck in PROCESSING >10min → auto ERROR.

RULE-007: OUTPUT CLEANUP
  All generated PDF operation output files MUST be
  auto-deleted after 24 hours.

RULE-008: STREAMING INTEGRITY
  If SSE stream breaks mid-response:
    1. Save partial response to DB
    2. Mark message as incomplete: true
    3. Show retry button in UI

## Data Schema

### USER
- id: UUID (PK)
- email: string (unique)
- full_name: string
- plan: enum [free, pro]
- monthly_messages: int (reset monthly)
- storage_used_bytes: bigint
- created_at: timestamp

### DOCUMENT
- id: UUID (PK)
- user_id: FK → USER
- title: string
- original_filename: string
- file_path: string
- file_size_bytes: bigint
- page_count: int
- status: enum [UPLOADED, PROCESSING, READY, ERROR]
- processing_progress: int (0-100)
- faiss_index_path: string
- chunk_count: int
- error_message: string
- created_at: timestamp

### DOCUMENT_CHUNK
- id: UUID (PK)
- document_id: FK → DOCUMENT
- chunk_index: int
- content: text
- page_number: int
- faiss_vector_id: int
- token_count: int

### CHAT_SESSION
- id: UUID (PK)
- document_id: FK → DOCUMENT
- user_id: FK → USER
- title: string
- created_at: timestamp
- updated_at: timestamp

### MESSAGE
- id: UUID (PK)
- session_id: FK → CHAT_SESSION
- role: enum [user, assistant]
- content: text
- source_chunk_ids: int[]
- tokens_used: int
- is_complete: boolean (default true)
- created_at: timestamp

### PDF_OPERATION
- id: UUID (PK)
- user_id: FK → USER
- document_id: FK → DOCUMENT
- operation_type: string (merge/split/compress/ocr)
- status: enum [PENDING, PROCESSING, COMPLETED, FAILED]
- parameters: jsonb
- output_file_path: string
- error_message: string
- created_at: timestamp
- completed_at: timestamp

## Tool Registry

TOOL-001: setup_django_project
  Status: [x] COMPLETED
  Depends on: nothing

TOOL-002: create_database_models
  Status: [x] COMPLETED
  Depends on: TOOL-001

TOOL-003: implement_jwt_auth
  Status: [x] COMPLETED
  Depends on: TOOL-002

TOOL-004: pdf_processing_pipeline
  Status: [x] COMPLETED
  Depends on: TOOL-002

TOOL-005: rag_chat_endpoint
  Status: [x] COMPLETED
  Depends on: TOOL-004

TOOL-006: pdf_tools_endpoints
  Status: [x] COMPLETED
  Depends on: TOOL-002

TOOL-007: nextjs_scaffold
  Status: [x] COMPLETED
  Depends on: nothing

TOOL-008: landing_page
  Status: [x] COMPLETED
  Depends on: TOOL-007

TOOL-009: auth_pages
  Status: [x] COMPLETED
  Depends on: TOOL-007, TOOL-003

TOOL-010: app_shell
  Status: [x] COMPLETED
  Depends on: TOOL-007

TOOL-011: chat_interface
  Status: [x] COMPLETED
  Depends on: TOOL-010, TOOL-005

TOOL-012: pdf_tools_panel
  Status: [x] COMPLETED
  Depends on: TOOL-010, TOOL-006

TOOL-013: watchdog_service
  Status: [x] COMPLETED
  Depends on: TOOL-004

TOOL-014: cleanup_service
  Status: [x] COMPLETED
  Depends on: TOOL-006

## Style Rules

DESIGN-001: COLOR SYSTEM
  Primary:     #E5533C  (coral red)
  Background:  #0A0E1A  (dark navy)
  Surface:     #111827  (cards)
  Surface-2:   #1F2937  (hover)
  Border:      #374151
  Text:        #F9FAFB
  Text-Muted:  #9CA3AF
  Success:     #10B981
  Error:       #EF4444

DESIGN-002: TYPOGRAPHY
  Font: Inter (Google Fonts)

DESIGN-003: ANIMATIONS
  Page transitions: framer-motion fade + slide
  Chat bubbles: slide-in from bottom
  Streaming text: typewriter cursor blink
