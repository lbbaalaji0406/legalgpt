---
title: SaulGPT Legal Intelligence API
emoji: ⚖️
colorFrom: yellow
colorTo: indigo
sdk: gradio
sdk_version: 5.20.0
app_file: app.py
pinned: false
license: mit
---

# ⚖️ SaulGPT — Indian Legal Intelligence, Grounded in the Statute Book

> **An AI legal assistant for Indian law.** Describe your problem in plain words. SaulGPT finds the
> relevant sections of Indian statutes, shows you exactly which ones it relied on, lays out your options,
> and drafts the document you need as an editable `.docx`.
>
> Built on a **6-layer retrieval-augmented (RAG) pipeline**, a **3-phase Virtual Counsel workflow**
> (Discovery → Strategy → Drafting / Advocate Mode), and a **verification layer** that checks every
> answer against the retrieved law and flags repealed IPC / CrPC / Evidence Act references.

**🌐 Live app: https://legalgpt-india.web.app**: sign up with any email and paste a free
[Groq API key](https://console.groq.com/keys). Getting one takes about 30 seconds, and it stays in your browser.

![SaulGPT sign-in page](docs/images/saulgpt-sign-in.png)

> ⚠️ **Not legal advice.** SaulGPT gives procedural guidance and drafts for review. AI answers can be
> wrong: always check the cited sections, and consult a qualified advocate before acting.

---

## 🌟 At a glance

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         SAULGPT CAPABILITIES                             │
├──────────────────────────────────────────────────────────────────────────┤
│  1. 💬 Grounded legal Q&A with a Sources panel (sections it relied on)   │
│  2. 🧭 Virtual Counsel: Discovery → Strategy → Drafting / Advocate Mode  │
│  3. 📄 Interview-based drafting of 10 document types → editable .docx    │
│  4. 🔍 Contract review: clause-by-clause risk flags (PDF / DOCX / TXT)   │
│  5. 🛡️ Evidence Locker: cheque-memo reading, §138 clock, §63 BSA cert    │
│  6. 👑 Trial Studio: mock cross-examination with a live exposure score   │
│  7. 🇮🇳 2024 transition: IPC→BNS, CrPC→BNSS, Evidence Act→BSA warnings  │
│  8. ✅ Validation: NLI fact-check + critic model + offence-schedule data  │
│  9. 🔐 Login, private chats, per-user Groq keys, rate limits             │
│ 10. ☁️ Chats synced across devices (Supabase Postgres)                   │
└──────────────────────────────────────────────────────────────────────────┘
```

| | Status |
| :--- | :--- |
| Live deployment | Frontend on Firebase Hosting, backend on Hugging Face Spaces, database on Supabase |
| Tested | 34 automated backend tests + a live smoke test; Q&A, drafting, contract review, Evidence Locker, Trial Studio and history were tested end to end on the live site (Dec 2026) |
| Cost to run | Free tiers only (Groq, Hugging Face, Supabase, Firebase) |

---

## 🏛️ System architecture

```
                    ┌───────────────────────────────────────────┐
                    │  Browser: React 18 + Vite + Tailwind      │
                    │  legalgpt-india.web.app (Firebase CDN)    │
                    └─────────────────────┬─────────────────────┘
                                          │  HTTPS: login token + user's own Groq key
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  Backend: FastAPI inside Gradio 5.20 (Hugging Face Spaces)                      │
│                                                                                 │
│  security guard (every route) → login check · rate limits · per-user Groq key   │
│                                                                                 │
│  ┌───────────────────────┐  ┌────────────────────┐  ┌────────────────────────┐  │
│  │ Virtual Counsel       │  │ 6-layer answer     │  │ Tools                  │  │
│  │ Triage → Discovery →  │─▶│ pipeline (below)   │  │ Drafting · Contracts · │  │
│  │ Strategy → Draft/IRAC │  │                    │  │ Evidence · Trial Studio│  │
│  └───────────────────────┘  └─────────┬──────────┘  └────────────────────────┘  │
└────────────────────────────────────────┼────────────────────────────────────────┘
               ┌──────────────────────────┼──────────────────────────┐
               ▼                          ▼                          ▼
     ┌──────────────────┐      ┌────────────────────┐      ┌──────────────────┐
     │ Groq LLMs        │      │ ChromaDB           │      │ Supabase         │
     │ qwen3.8-27b      │      │ ~2,449 law chunks  │      │ PostgreSQL       │
     │ gpt-oss-120b/20b │      │ (13 act files)     │      │ users · chats    │
     └──────────────────┘      └────────────────────┘      └──────────────────┘
```

### The 6-layer answer pipeline

```
                               [ USER QUESTION / GRIEVANCE ]
                                            │
                                            ▼
  LAYER 1 · Understanding ──── domain, intent, acts and sections mentioned, dates, Hindi detection
                                            │
                                            ▼
  LAYER 2 · Retrieval ──────── ChromaDB dense search (all-MiniLM-L6-v2)
                               + BM25 keyword search
                               + cross-encoder re-ranking (ms-marco-MiniLM-L-6-v2)
                               → top ~8 sections, new codes (BNS/BNSS/BSA) and old ones side by side
                                            │
                                            ▼
  LAYER 3 · Answer ─────────── qwen/qwen3.8-27b, told to use ONLY the retrieved law,
                               + official offence classification (BNSS First Schedule)
                                            │
                                            ▼
  LAYER 4 · Validation ─────── DeBERTa-v3 NLI fact-check against the sources
                               + critic model reviews and patches flawed statements
                               + repealed-law detection (IPC → BNS, CrPC → BNSS, IEA → BSA)
                                            │
                                            ▼
  LAYER 5 · Web fallback ───── Indian legal sites, only when the local law database has nothing relevant
                                            │
                                            ▼
  LAYER 6 · Scoring ────────── confidence score, hallucination flag, related-law insights
                                            │
                                            ▼
                    [ ANSWER + SOURCES PANEL + OLD-LAW WARNINGS ]
```

Each step logs its own timing (`[Timing] …` in the server logs), so slow steps can be found and fixed.

### The Virtual Counsel workflow

```
  "My employer hasn't paid my salary for 3 months"
                     │
                     ▼
  ┌──────────────┐  general question?  ┌────────────────────────────┐
  │   TRIAGE     │────────────────────▶│ 6-layer pipeline → answer  │
  └──────┬───────┘                     └────────────────────────────┘
         │ personal grievance
         ▼
  ┌──────────────┐  up to 3 questions, enforced in code; tone matches the user's state
  │  DISCOVERY   │  → builds a profile: who, what, when, evidence, desired outcome
  └──────┬───────┘
         ▼
  ┌──────────────┐  SWOT analysis + exactly 4 options (path_a … path_d),
  │  STRATEGY    │  each routed to "document" or "pathfinder"
  └──────┬───────┘
         ├── document ───▶ DRAFTING: interview → scrutiny (limitation etc.) → "Shall I draft?" → .docx
         ├── pathfinder ─▶ step-by-step procedure (which forum, which form, what order)
         └── ⚖ Advocate ──▶ IRAC brief: Facts · Issues · Rule · Application (both sides) · Conclusion
```

A document is only generated after **three gates**: the user picks a document option, scrutiny passes,
and the user explicitly confirms.

---

## 🚀 Features in detail

### 1. 💬 Grounded legal Q&A
* Answers come from the retrieved statute text, and the **Sources** panel lists every section used.
* Old-law mentions (IPC, CrPC, Evidence Act) trigger a notice mapping them to BNS / BNSS / BSA.
* Offence questions use the **official BNSS First Schedule** (cognizable / bailable / triable by) instead
  of letting the model guess.

### 2. 📄 Interview-based document drafting
The drafter asks only for the facts it still needs. It extracts several facts from one free-text answer
(names, addresses, amounts, dates), then builds a formatted Word file: Times New Roman, 1-inch margins,
numbered paragraphs, signature block, enclosures and a disclaimer.

| Family | Document types |
| :--- | :--- |
| Letters / notices | Legal notice · Cheque-bounce notice (§138 NI Act) · Employment notice · Eviction notice |
| Complaints / pleadings | FIR complaint · Consumer complaint · Plaint |
| Affidavits | Affidavit |
| Agreements | Rental agreement · Partnership deed |

### 3. 🔍 Contract review
Upload a PDF, DOCX or TXT. SaulGPT reviews it clause by clause and flags risky terms, for example restraint
of trade (§27 Contract Act), restrictions on legal remedies (§28) and wage terms under the Labour Codes.

### 4. 🛡️ Evidence Locker (Section 63 BSA)
| Step | What happens |
| :--- | :--- |
| Upload | Image of a bank cheque-return memo |
| Read | A vision model extracts amount, drawer, payee, bank, return reason and date |
| Calculate | The §138 NI Act deadlines (30-day notice window) are computed **in code**, not by the AI |
| Certify | A Section 63 BSA certificate (PDF) with the file's SHA-256 hash, via a signed, expiring link |
| Practise | One click loads the evidence into Trial Studio |

### 5. 👑 Trial Studio
* **Moot court:** an opposing counsel cross-examines you on your own facts, one pointed question at a time.
* **Exposure score:** each answer moves your vulnerability score up or down, with the reason.
* **Corner coach:** a confidential side panel with suggested objections and safer answers (not re-tested live).
* **Landmark cases:** cheque-bounce and contract scenarios are matched to real Supreme Court cases
  (e.g. *Bir Singh v. Mukesh Kumar*, (2019) 4 SCC 197). See Limitations for the rest of the case index.

### 6. 🔐 Security for a public app
| Protection | How |
| :--- | :--- |
| Default-deny | Every `/api/*` route needs a login except health, sign-up and login, including routes added later |
| Bring your own key | Each user's Groq key is used for their requests; the server's key is never used for users |
| Private data | Session ids are scoped per user, so chats, drafts and trials of one user are invisible to others |
| Rate limits | Sign-ups and logins per IP and per account; AI calls per user |
| Downloads | Documents need the owner's login or a signed link that expires in 24 h |
| Secrets | JWT secret and keys come from environment variables, never from code |

---

## ⏱️ Measured performance (live site, Dec 2026)

| Action | Time |
| :--- | :--- |
| Legal question answered (with sources) | ~33 s |
| Contract review | ~4 s |
| Evidence memo read + certificate | ~4–38 s |
| Cheque-bounce notice drafted (3 short turns) | ~70 s |
| Loading chat history | ~2 s |
| First visit after a quiet spell (server waking) | up to ~1 min |

---

## ⚠️ Limitations (honest status)

- **No judgment database.** SaulGPT is built on statute text. It has no case-law library like SCC Online or
  Manupatra; case references come from a web fallback.
- **Trial Studio's case index:** **11 hand-picked landmark cases** plus about 50,000
  **template-generated practice scenarios that are not real judgments**. These are being removed. Until
  then, treat any case name in Trial Studio other than the landmark cases as illustrative only.
- **Accuracy is not yet measured properly.** The evaluation set (`backend/eval_pipeline.py`) has only
  8 questions. A larger, lawyer-checked benchmark is the next priority.
- **Experimental, not verified live:** knowledge-graph (GNN) insights, Hindi-language answers, the
  struck-down-law guardrail (e.g. §66A IT Act), audio-admission analysis and Virtual Bench exist in the
  code but have not been tested end to end.
- **Free-tier limits:** Groq's free quota can briefly slow answers at busy times.

---

## 🛠️ Technology stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend (live)** | React 18, Vite 5, Tailwind CSS, lucide-react, jsPDF (`saulgpt-ui-clean/`) |
| **Frontend (classic, not deployed)** | React 18, Vite 5, hand-written CSS (`saulgpt-ui/`) |
| **Backend** | Python 3.10/3.11, FastAPI inside Gradio 5.20, python-docx |
| **AI models (Groq)** | `qwen/qwen3.8-27b` (answers, drafting, vision) · `openai/gpt-oss-120b` (review) · `openai/gpt-oss-20b` (fast checks) |
| **Retrieval** | ChromaDB · `all-MiniLM-L6-v2` embeddings · BM25 · `ms-marco-MiniLM-L-6-v2` cross-encoder |
| **Validation** | DeBERTa-v3 NLI · critic model · BNSS First Schedule data · repealed-law mapping |
| **Database** | Supabase PostgreSQL (SQLite when run locally) |
| **Hosting** | Firebase Hosting (frontend) · Hugging Face Spaces (backend) |

**Law database (`data/raw_data/`):** BNS, BNSS and BSA 2023; IPC, CrPC and Indian Evidence Act (for old → new
mapping); Constitution of India; Code of Civil Procedure; Negotiable Instruments Act; Hindu Marriage Act;
Motor Vehicles Act; Indian Divorce Act. About 2,449 chunks in total.

---

## 🔌 Main API endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/api/auth/signup`, `/api/auth/login` | Create an account / sign in |
| `POST` | `/api/chat` | Ask a question, answer Discovery, pick an option, draft |
| `GET` | `/api/document/{session_id}` | Download the drafted `.docx` |
| `POST` | `/api/upload` | Contract review |
| `POST` | `/api/evidence/upload` | Evidence Locker |
| `POST` | `/api/trial/start`, `/api/trial/turn`, `/api/trial/conclude` | Trial Studio |
| `GET` | `/api/conversations`, `/api/conversations/{id}` | Chat history |
| `GET` | `/api/health` | Health check (public) |

Full reference: [docs/API_REFERENCE.md](docs/API_REFERENCE.md).

---

## 📁 Repository structure

```
legalgpt/
├── app.py                    # Hugging Face entry point (Gradio + FastAPI)
├── backend/
│   ├── api_server.py         # API routes, Virtual Counsel state machine
│   ├── security.py, auth.py  # login, rate limits, per-user keys, signed links
│   ├── layer1_understanding.py … layer6_evaluator.py   # the answer pipeline
│   ├── agents/               # triage, researcher, drafter, reviewer
│   ├── discovery_agent.py, strategy_agent.py, irac_agent.py
│   ├── interview_state.py, document_generator.py       # drafting → .docx
│   ├── evidence_processor.py # Evidence Locker
│   ├── trial_studio/         # Trial Studio
│   ├── offence_schedule.py   # BNSS First Schedule classification
│   └── tests/                # 34 automated tests
├── saulgpt-ui-clean/         # live frontend
├── saulgpt-ui/               # classic frontend
├── data/raw_data/            # statute text
├── docs/                     # design documents
└── scripts/                  # launchers, live smoke test
```

---

## ⚡ Run it locally

You need Python 3.10/3.11, Node 18+ and a Groq API key. Copy `.env.example` to `.env` and set
`GROQ_API_KEY` and `JWT_SECRET`.

```bash
# Terminal 1: backend (port 8000)
cd backend
pip install -r requirements.txt
python -m uvicorn api_server:app --host 0.0.0.0 --port 8000
```

```bash
# Terminal 2: frontend (port 5174)
cd saulgpt-ui-clean
npm install
npm run dev
```

Open **http://localhost:5174**. On Windows, `scripts\start_clean.bat` starts both.

### Tests

```bash
python -m pytest backend/tests -q     # 34 tests: security, drafting, evidence clock, offences, database
python scripts/live_smoke.py          # read-only checks against the deployed site
```

---

## 📚 Documentation

| Document | Contents |
| :--- | :--- |
| [docs/SECURITY.md](docs/SECURITY.md) | Login, keys, rate limits and private sessions |
| [docs/FDD.md](docs/FDD.md) | Functional design: users, flows, document types |
| [docs/TDD.md](docs/TDD.md) | Technical design: pipeline, database schema, deployment |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | REST endpoints |
| [docs/CHANGELOG_DECISIONS.md](docs/CHANGELOG_DECISIONS.md) | Architecture decision records |
| [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) | Deploying to Hugging Face, Supabase and Firebase |

Some older documents (`docs/FEATURES.md`, `docs/ARCHITECTURE.md`, `ARCH.md`) describe earlier plans and may
not match the current app.

---

## 📄 License & disclaimer

* **Disclaimer:** SaulGPT provides AI-assisted legal information and drafts based on Indian statutes. It is not
  a law firm and does not create an advocate–client relationship.
* **License:** MIT.
