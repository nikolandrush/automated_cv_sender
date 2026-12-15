# Nikolay (Mykola) Andrushok
## AI/ML Engineer | Applied AI | LLM, RAG and AI Platforms

### Contact Information
- Email: nikolandrush@gmail.com
- WhatsApp: +380 99 500 9719
- Telegram: https://t.me/Chat_Gadyaev
- LinkedIn: https://www.linkedin.com/in/nikolay-andrushok-30085714/
- Location: Kharkiv, Ukraine; open to international remote work

### Professional Summary
AI/ML Engineer with 10+ years of commercial experience, from classical machine learning and deep learning (computer vision, NLP, time series, chatbots) through modern LLM/GenAI engineering — RAG, agentic orchestration, recommendation and forecasting systems. Builds complete AI capabilities end to end: data ingestion and contextual processing, model orchestration, retrieval and ranking, API integration, evaluation, and operational safeguards. Most recently owned the AI/ML direction of ExpoPlatform's AI products as the sole AI engineer: architecture, model/library selection, implementation, and integration.

### Technical Skills
| Area | Technologies and capabilities |
|---|---|
| Programming and backend | Python, SQL, C#, C++, C, Objective-C, FastAPI, Flask, REST, async Python |
| Databases and vector stores | PostgreSQL, MySQL, MS SQL Server, MongoDB, Qdrant, pgvector, Weaviate, Neo4j |
| Machine learning | scikit-learn, TensorFlow, Keras, PyTorch, transformers, classification, clustering, feature engineering, similarity scoring, evaluation workflows |
| NLP and language AI | spaCy, NLTK, BERT family (BERT, ModernBERT fine-tuning), entity extraction, summarisation, topic analysis, intent classification, OpenAI API, Ollama, Qwen |
| LLM and agents | LangChain, LangGraph, LlamaIndex, tool calling, structured outputs, state machines, checkpointing, retry and fallback design, SQL-safe orchestration |
| Retrieval and search | RAG, embeddings, dense and sparse retrieval, BM25, hybrid search, CrossEncoder reranking, contextual and hierarchical chunks, GraphQL query generation |
| Recommendation and forecasting | Candidate filtering, distance-sensitive scoring, exact-match bonuses, weighted aggregation, precision penalties, feature stores, temporal links, time-series/forecasting pipelines |
| Data engineering | pandas, NumPy, Airflow, Databricks, Snowflake, ingestion, normalisation, deduplication, versioning, leakage-safe splits, provenance |
| Platform and delivery | Docker, Git, GitHub, GitLab, Bitbucket, Jira, AWS (ECS/Fargate, ECR, CloudWatch, Secrets Manager), Azure (basic), RabbitMQ/AMQP, SSE |
| Methodologies | Scrum, Kanban, statistics and probability for applied ML |

### Professional Experience

#### ExpoPlatform — ML Engineer / GenAI Developer
**Sep 2025–Present**
- Owned the AI/ML direction as the sole AI Engineer, including architecture, model and library selection, implementation, integration, and technical control.
- Built conversational, recommendation, and retrieval capabilities using Python, FastAPI, PostgreSQL, LangGraph, embeddings, ranking, deterministic safeguards, and resilient service integration (see Selected Projects: AI Event Assistant, Enterprise RAG Knowledge Assistant, Real-Time Event Recommendation Platform).
- Designed multi-tenant AI service boundaries covering intent routing, scoped SQL, checkpoints, access control, streaming responses, and operational diagnostics.

#### SoftTeco — Machine Learning Engineer
**Jul 2021–Dec 2025**
Delivered a sequence of client ML engineering projects spanning computer vision, NLP, recommendation and LLM/RAG systems:
- **Skin lesion recognition and classification** (Jun 2022–Apr 2023) — image-quality analysis and partial lesion segmentation for a dermatology imaging pipeline, using PIL, OpenCV, Keras, TensorFlow and Databricks/Azure.
- **Autonomous drone return-to-home navigation** (Mar–Apr 2023) — vision-based navigation that let a drone recover its flight path after losing its control signal (Python, TensorFlow); placed top-5 in a competition challenge.
- **Company-knowledge chatbot** (Aug–Dec 2023) — website-grounded Q&A; replaced a slow Whoosh/spaCy/Keras/BERT search path with LlamaIndex-based real-time retrieval and streaming.
- **Crypto transaction database assistant** (Oct 2024–Jan 2025) — natural-language-to-GraphQL chatbot over a large transaction database, plus a RAG-style knowledge base for trading/crypto Q&A (LangChain, OpenAI API, GraphQL, Weaviate).
- **Correspondence-analysis chatbot** (Jan–May 2025) — entity/graph extraction over chat exports (Rocket.Chat, Flock) across PostgreSQL, Weaviate and Neo4j; fine-tuned a ModernBERT classifier (~500 labeled examples) for query routing, generated SQL/vector/Cypher queries by intent, and composed answers with GPT-4.5.
- **News ingestion, clustering and forecasting pipeline — SPEKTR** (Jul–Dec 2025) — see Selected Projects.

#### MeYes — Head of Artificial Intelligence
**Feb–Jun 2024**
- Led a telehealth nutrition-planning product: patients upload medical documents and describe symptoms; a rule-based engine builds a personalised nutrition plan from nutritionist rules, enhanced with a RAG layer (LlamaIndex) for plan variety; deployed on AWS.
- Directed AI/ML technical decisions for the product's applied-AI initiatives as head of the ML function.

#### Earlier Machine Learning Engineering — Contract/Freelance Projects
**2016–2021**
- **Document classification (construction-topic texts)**, Team Leader + ML Engineer, Feb–Jul 2021 — benchmarked embeddings (GloVe, fastText) against classical models; TF-IDF with a KNN/Random Forest ensemble gave the best results.
- **Meeting bot**, Sep 2020–Jan 2021 — joined audio/video meetings, transcribed and summarised discussion (GPT-2) and extracted presenter/key points (spaCy).
- **Public-services chatbot**, Mar–Aug 2020 — modelled government departments as a dialogue graph (Rasa NLU/Core/X) with spaCy-based intent/entity recognition.
- **Automated text parser**, Dec 2019–Mar 2020 — crawler/bs4/justext pipeline cleaning and labelling text from databases, URLs and XML/CSV for training-data preparation.
- **Image labelling**, Sep–Nov 2019 — CNN/GAN-based theme detection (Keras, TensorFlow, MXNet, TF Object Detection API).
- **Spam detector**, Feb–Sep 2019 — BERT-vectorised ensemble classifier for email spam detection.
- **Trading bot**, Jan 2018–Jan 2019 — time-series prediction and stochastic-process analysis (Keras, TensorFlow, pandas, sklearn).
- **Article generator**, Dec 2017–Jan 2018 — template-based Russian-language article generation sourced from scraped financial news (Keras, LSTM).
- **Travel-company chatbot**, Feb–Dec 2017 — Dialogflow + Keras/LSTM conversational booking assistant.
- **Game NPC AI**, Oct–Dec 2016 — RAIN AI/Unity 3D behaviour system for NPCs in a mobile GTA-style game.

#### Confidential Defense-Sector Engagements
*Additional contract engineering work for defense-sector clients (employer and project names withheld in every case):*
- **Geospatial data processing and mapping** — windowed raster ingestion, geometry/CRS alignment, regional caching, map-artifact compilation from STAC/COG sources.
- **Document- and audio-derived retrieval pipelines** — document parsing/chunking, embedding-aware retrieval with vector-index and offline fallback, source-filtered answer composition.
- **Embedding-model training for noisy conversational data** — dataset preparation (contextual units, provenance, leakage-safe splits) and a fine-tuned sentence-transformer encoder.
- **Secure document storage** — hierarchical RBAC, versioning, WebAuthn/passkey authentication, encrypted backups.
- No operational specifics, locations, or classified details are disclosed for any of the above.

### Selected Projects

#### AI Event Assistant — Multi-Tenant Conversational System
**ExpoPlatform | AI Engineer and sole AI/ML owner | Apr 2026–Sep 2026**
- Built a FastAPI assistant for natural-language questions over live event data.
- Implemented LangGraph state orchestration, intent routing, bounded tool execution, pending-intent recovery, invalid-output handling, PostgreSQL checkpoints, turn idempotency, and SSE delivery.
- Added tenant-aware connection pools, scoped SQL, deterministic grounding, AMQP/TLS recommendation integration, and Docker/AWS ECS/Fargate delivery components.

#### Enterprise RAG Knowledge Assistant
**ExpoPlatform | AI / Backend Engineer contribution | Feb 2026–Aug 2026**
- Built retrieval orchestration, context construction, source attribution, and post-processing for a Confluence knowledge assistant.
- Implemented hierarchical parent/child chunks, dense and sparse Qdrant search, BM25, deduplication, CrossEncoder reranking, threshold filtering, page-version metadata, and caller-aware access control.

#### Real-Time Event Recommendation Platform
**ExpoPlatform | Software / ML Engineer contribution | Jul 2025–Aug 2026**
- Implemented event-data loading, candidate filtering, category-distance scoring, exact-match bonuses, weighted aggregation, precision penalties, and ranking.
- Worked on feature-store synchronisation, cache layers, strict parent-category matching, RabbitMQ/Amazon MQ workers, and PostgreSQL/pgvector flows.

#### SPEKTR News Forecasting and Local AI Pipelines
**SoftTeco client project | Jul–Dec 2025**
- Built staged ingestion, normalisation, relevance classification, entity and relation processing, embeddings, daily clustering, cross-day linking, temporal trends, argument maps, and forecasting-oriented reports.
- Implemented local Ollama/Qwen routing, retries, caching, and separation between deterministic filtering, LLM classification, semantic grouping, and forecasting stages.

### Personal / Pet Projects
*In-development, self-directed projects — not client or employer deliverables.*

- **MYKOLA AI** (pet project) — personal voice-activated assistant prototype: wake-word/VAD handling, calibration flow, and a Qt UI foundation.
- **AI Creative Evaluator** (pet project) — creative/ad content evaluation workflow: input analysis → model-assisted scoring → structured feedback.
- **JobPlace Analytic** (pet project) — Django platform with a strict read-only database router for an external news dataset, plus related topic/embedding analysis.
- **JobPlace Workspace Platform** (pet project) — separate multi-tenant workspace/project platform: own database, auth, and workspace UI.
- **Zemelny** (pet project) — Next.js web application in the land/real-estate domain.
- **DevLink** (pet project) — remote development/control tooling: authenticated command/control protocol with gateway and client components.
- **RadarTerra** (pet project) — agent-to-agent (A2A) / MCP tool-invocation experiments and protocol integration.
- **Delivery EDA & Forecasting** (pet project) — Streamlit tool parsing delivery logs and forecasting counts with scikit-learn.
- **News Analyzer** (pet project) — CLI OSINT/news analysis tool with batched LLM summarisation.
- **Other early-stage repositories** (pet project) — ErikFreight (logistics tooling), SignalFlow, and a Remote Access Control Center: exploratory repositories without a completed implementation yet.

### Education
Kharkiv National University of Radio Electronics.
Faculty of Computer Science, Department of AI Systems.
Degree: Bachelor's and Specialist's degrees (Master's-level qualification).
Graduation year: 2016.

### Languages
- Ukrainian — Native
- Russian — Native
- English — B2 (Upper-Intermediate)
