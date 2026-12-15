# Master Project Inventory

Single source of truth for every project referenced across the resumes. Built
from `AI_ENGINEERING_INTERVIEW_KNOWLEDGE_BASE_v3.md` (HP code/config audit)
and `CV_12_10_26_smile.pdf` (dated client engagements). Resumes are generated
from this table, not the other way round — if a resume needs a project that
isn't here, add it here first with real evidence.

**Confidentiality:** defense-sector projects keep no employer or project
names in any resume; only the technical area is disclosed, per explicit
instruction. Rows below name them for internal tracking only — never copy the
project names into a resume or cover letter.

**Evidence status** is carried over from the knowledge base: `CODE VERIFIED` /
`CONFIG VERIFIED` / `DOC VERIFIED` / `NOT VERIFIED`. A resume should not
present a `NOT VERIFIED` item with specific metrics or outcomes.

## Commercial — SoftTeco client engagements (Jul 2021–Dec 2025)

| Project | Dates | Task | Key tech | Evidence |
|---|---|---|---|---|
| Skin lesion recognition & classification | Jun 2022–Apr 2023 | Image-quality analysis and partial lesion segmentation for a dermatology imaging pipeline | PIL, OpenCV, Keras, TensorFlow, Databricks/Azure | DOC VERIFIED (CV_12_10_26_smile.pdf) |
| Autonomous drone return-to-home navigation | Mar–Apr 2023 | Vision-based navigation recovering flight path after signal loss; top-5 in a competition | Python, TensorFlow | DOC VERIFIED |
| Company-knowledge chatbot | Aug–Dec 2023 | Website-grounded Q&A; replaced Whoosh/spaCy/Keras/BERT search with LlamaIndex real-time retrieval + streaming | LlamaIndex, spaCy, BERT | DOC VERIFIED |
| Crypto transaction database assistant | Oct 2024–Jan 2025 | NL-to-GraphQL chatbot over a transaction DB, plus a RAG-style knowledge base for trading Q&A | LangChain, OpenAI API, GraphQL, Weaviate | DOC VERIFIED |
| Correspondence-analysis chatbot | Jan–May 2025 | Entity/graph extraction over chat exports (Rocket.Chat, Flock); fine-tuned ModernBERT classifier (~500 labeled examples) for query routing; SQL/vector/Cypher retrieval | ModernBERT, PostgreSQL, Weaviate, Neo4j, GPT-4.5 | DOC VERIFIED |
| SPEKTR News Forecasting | Jul–Dec 2025 (SoftTeco client project) | Staged ingestion, relevance cascade, entity/embedding processing, daily clustering, cross-day linking, forecasting reports | Ollama/Qwen, pgvector, Qdrant, PostgreSQL | CODE + CONFIG + DOC VERIFIED |

## Commercial — other employers

| Project | Employer | Dates | Task | Key tech | Evidence |
|---|---|---|---|---|---|
| AI Event Assistant | ExpoPlatform | Apr 2026–Sep 2026 (role from Sep 2025) | Multi-tenant conversational assistant over live event data; LangGraph orchestration, tool-calling, checkpoints | FastAPI, LangGraph, PostgreSQL, SSE | CODE VERIFIED + DOC |
| Enterprise RAG Knowledge Assistant | ExpoPlatform | Feb 2026–Aug 2026 | Confluence-grounded RAG: hierarchical chunking, dense+sparse retrieval, CrossEncoder reranking, access filtering | Qdrant, BM25, CrossEncoder | CODE VERIFIED + CONFIG |
| Real-Time Event Recommendation Platform | ExpoPlatform | Jul 2025–Aug 2026 | Category-distance scoring, strict matching, feature-store sync, ranking | PostgreSQL/pgvector, RabbitMQ | CODE VERIFIED + DOC |
| Telehealth nutrition RAG layer | MeYes | Feb–Jun 2024 | Rule-based nutrition plans enhanced with a LlamaIndex RAG layer for plan variety; deployed on AWS | LlamaIndex, AWS | DOC VERIFIED |

## Commercial — pre-2021 contract/freelance (full list, see master resume)

Document classification (Feb–Jul 2021), Meeting bot (Sep 2020–Jan 2021),
Public-services chatbot (Mar–Aug 2020), Automated text parser (Dec 2019–Mar
2020), Image labelling (Sep–Nov 2019), Spam detector (Feb–Sep 2019), Trading
bot (Jan 2018–Jan 2019), Article generator (Dec 2017–Jan 2018), Travel-company
chatbot (Feb–Dec 2017), Game NPC AI (Oct–Dec 2016). Dates and tools: DOC
VERIFIED (CV_12_10_26_smile.pdf).

## Confidential defense-sector (no names/employers in any resume)

| Technical area | What it covers | Knowledge-base source (internal only) | Evidence |
|---|---|---|---|
| Geospatial data processing & mapping | Windowed raster ingestion, geometry/CRS alignment, regional caching, STAC/COG sources, map-artifact compilation | MapForge (Mooving Pugach) | CODE VERIFIED |
| Document/audio-derived retrieval pipelines | Document parsing/chunking, embedding-aware retrieval with Qdrant/JSONL fallback, hosted/local provider routing, source-filtered answer composition | DIS (Mooving Pugach); static-moov analytics | CODE VERIFIED |
| Embedding-model training for noisy conversational data | Dataset preparation (contextual units, provenance, leakage-safe splits), fine-tuned sentence-transformer encoder, contrastive/triplet training | Radio Embedding Factory; Radio Embedding Encoder | CODE VERIFIED; no human-reviewed quality metrics |
| Secure document storage | Hierarchical RBAC, versioning, WebAuthn/passkey auth, AES-GCM encrypted backups | Gurnalu | CODE VERIFIED for mechanisms; no security audit |

## Personal / pet projects (in-development, not client deliverables)

| Project | Status | What it is | Key tech | Evidence |
|---|---|---|---|---|
| MYKOLA AI | in development | Personal voice-activated assistant: wake-word/VAD, calibration flow, Qt UI | Python, Qt | DOC/NOT VERIFIED (overview only) |
| AI Creative Evaluator | in development | Creative/ad evaluation workflow: input analysis → model-assisted scoring → structured feedback | — | DOC/NOT VERIFIED |
| JobPlace Analytic | in development | Django platform with a strict read-only DB router for an external news dataset | Django, PostgreSQL | CODE VERIFIED for the router; rest DOC |
| JobPlace Workspace Platform | in development | Separate multi-tenant workspace/project platform (own DB, auth, workspace UI) — distinct repo from JobPlace Analytic | — | DOC VERIFIED (architecture only) |
| SPEKTR-adjacent news forecasting (JobPlace side) | in development | Forecasting code (ingestion, clustering, temporal links) living in a JobPlace-adjacent repo; not proven to run inside the Django app | — | CODE VERIFIED (repo); NOT VERIFIED (coupling) |
| Zemelny | in development | Next.js web app in the land/real-estate domain | Next.js | DOC VERIFIED (repo exists); not AI/ML-heavy |
| DevLink | in development | Remote development/control tooling: authenticated command/control protocol, gateway + client | — | DOC VERIFIED (protocol/README) |
| RadarTerra | research/experimental | Agent-to-agent (A2A) / MCP tool-invocation protocol experiments | — | DOC VERIFIED (overview only); exact agent/runtime not re-audited |
| Delivery EDA & Forecasting | local tool | Streamlit tool parsing delivery logs from DOCX, forecasting counts | python-docx, scikit-learn | DOC/NOT VERIFIED |
| News Analyzer | local tool | CLI OSINT/news analyzer with batched LLM summarisation | requests, BeautifulSoup, OpenAI API | DOC/NOT VERIFIED |
| ErikFreight | early-stage / empty repository | Logistics-tooling idea; repository has no implementation yet | — | NOT VERIFIED — do not claim specific functionality (e.g. STT/CRM integration) until code exists |
| SignalFlow | early-stage | Additional repository outside the main portfolio; no established architecture yet | — | NOT VERIFIED |
| Remote Access Control Center | early-stage / empty repository | Tracked separately from DevLink; incomplete | — | NOT VERIFIED |

Excluded from every resume (no HP source code per knowledge-base v3 §1.3):
SoftTeco-unrelated historical items such as Cyber Police, Crypto-Chat
Prototype, Telegram Corpus Analysis, Prozorro Scraper. If one of these is
ever needed on a resume, it must first be re-verified against real source
code, not re-added from an old description.

## Open items to verify before the next resume pass

- JobPlace Analytic vs. the SPEKTR-adjacent forecasting code: confirm whether
  the forecasting pipeline actually runs inside the Django app, or keep them
  described as two separate pieces (current default: separate).
- RadarTerra's exact current functionality beyond "A2A/MCP experiments" —
  needs a targeted code pass before adding more detail to any resume.
- ErikFreight / SignalFlow / Remote Access Control Center — only list them if
  and when there is real code to describe; until then keep them out of
  detailed project sections (an honest one-line "early-stage" mention is the
  ceiling).
