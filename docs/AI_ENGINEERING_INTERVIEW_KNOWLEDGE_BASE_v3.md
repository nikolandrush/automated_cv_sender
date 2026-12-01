# AI Engineering Interview Knowledge Base v2 — HP only

**Дата:** 2026-11-30  
**Область:** только проекты и репозитории, доступные в `/home/nik/work` на ноутбуке HP.  
**Назначение:** инженерная база для интервью AI Engineer / ML Engineer / Applied AI Engineer.  
**Правило доказательности:** код и конфигурация имеют приоритет над README и историческими описаниями.  
**Конфиденциальность:** для военных проектов сохранены архитектура, алгоритмы и ML-детали, но исключены реальные позывные, координаты, частоты, маршруты, подразделения и содержание перехватов.

## Как пользоваться документом

`CODE VERIFIED` — утверждение подтверждено текущим исходным кодом.  
`CONFIG VERIFIED` — подтверждено конфигурацией, схемой или dependency-файлом.  
`TEST VERIFIED` — тест фактически запускался.  
`TESTS INSPECTED — NOT EXECUTED` — тест прочитан, но в этой работе не запускался.  
`DOC VERIFIED` — подтверждено техническим документом.  
`USER CONFIRMED` — подтверждено пользователем.  
`INFERRED` — обоснованный вывод.  
`NOT VERIFIED` — проверить по HP не удалось.

Текущая работа была выборочной технической верификацией, поэтому для проектов без отдельного кода-разбора сохраняются пробелы. Наличие dependency, README или experiment artifact не доказывает production-использование.

## Содержание

1. [HP inventory и границы](#1-hp-inventory-и-границы)
2. [Self-Hosted LLM Engineering](#2-self-hosted-llm-engineering)
3. [ExpoPlatform](#3-expoplatform)
4. [Personal AI и JobPlace](#4-personal-ai-и-jobplace)
5. [Militar / local AI systems](#5-militar--local-ai-systems)
6. [Cross-Project Technical Overview](#6-cross-project-technical-overview)
7. [Technical Interview Index](#7-technical-interview-index)
8. [Coverage, exclusions and gaps](#8-coverage-exclusions-and-gaps)

---

## 1. HP inventory и границы

### 1.1 Классифицированная HP-инвентаризация

| Проект | Канонический путь | Git root | Категория | Состояние | Содержательная реализация? | Основной портфель? |
|---|---|---|---|---|---|---|
| AI Event Assistant | `expoplatform/ai-event-assistant` | same | полноценный проект | код доступен | да | да |
| Recommendation Service | `expoplatform/recommendation-service` | same | полноценный проект | код доступен | да | да |
| ExpoPlatform RAG Service | `expoplatform/ExpoAssistant/rag-service` | same | полноценный проект | код доступен | да | да |
| MYKOLA AI | `my/garvis_mykola/mykola` | same/проверить | самостоятельный проект в разработке | код доступен, обзор | да | да |
| AI Creative Evaluator | `my/ai-creative-evaluator-main` | same/не подтверждено | самостоятельный проект в разработке | код и планы доступны | да | да |
| JobPlace Analytic | `my/jobplace/job_place` | `/home/nik/work/my/jobplace/job_place` | полноценный проект | Django-код доступен | да | да |
| SPEKTR News Forecasting | `my/jobplace/news_forecast/docker_volumes/news_forecasting` | `/home/nik/work/my/jobplace/news_forecast/docker_volumes/news_forecasting` | полноценный проект / forecasting system | код доступен | да | да |
| JobPlace Workspace Platform | `my/jobplace/jobplace_workspace_platform` | same/не проверено | самостоятельный проект в разработке | код доступен, обзор | да | да |
| RadarTerra | `my/тест/А2А, мсп` | same/не проверено | исследовательский/экспериментальный проект | код доступен, обзор | частично | да |
| Zemelny | `my/земельный` | same/не проверено | самостоятельный web-проект в разработке | код доступен | да | да |
| DevLink | `my/devlink` | same/не проверено | полноценный проект в разработке | код/протоколы доступны | да | да |
| Remote Access Control Center | `my/remote_access` | same | отдельная реализация в разработке | empty/incomplete | ограниченно | да |
| ErikFreight | `my/тест/Eric_logistik` | same | пустой/неполный репозиторий | empty/incomplete | нет доказательств | да |
| static-moov | `my/militar/static-moov` | `/home/nik/work/my/militar/static-moov` | полноценный проект | код доступен | да | да |
| Radio Embedding Factory | `my/militar/radio-embedding-factory` | `/home/nik/work/my/militar/radio-embedding-factory` | отдельный research/data project | код доступен | да | да |
| Radio Embedding Encoder | `my/militar/profanity_fuck` | no Git root detected | research/training project | code/experiments | да | да |
| Delivery EDA / Forecast | `my/militar/EDA` | no Git/не проверено | исследовательский/локальный инструмент | код доступен | да | да |
| News Analyzer (OSINT) | `news_analizer` | no Git root detected | локальный инструмент | код доступен | да | да |
| Gurnalu Secure Storage | `my/militar/gurnalu` | no Git root detected | полноценный security project | код доступен | да | да |
| Mooving Pugach / DIS + MapForge | `my/militar/mooving_pugach` | `/home/nik/work/my/militar/mooving_pugach` | полноценный multi-service project | код доступен | да | да |
| Future War Simulator | `my/militar/env_war/UnityProject` | same/не проверено | experimental PoC | tutorial/early PoC | ограниченно | да |
| SignalFlow | `my/SignalFlow` | same/не проверено | дополнительный HP-репозиторий | обзорная доступность | не установлено | нет |
| Food Inventory Matching | `my/тз/food-inventory-task` | no Git/не проверено | отдельное тестовое задание | task repository | ограниченно | нет |

**Итоги классификации:** обнаружено 23 HP-позиции; 15 подтверждённых самостоятельных проектов основного портфеля с содержательной реализацией; 2 дополнительные позиции вне основного портфеля (SignalFlow и Food Inventory Matching); 4 исследовательские/экспериментальные позиции (RadarTerra, Radio Factory, Radio Encoder, Delivery EDA); 1 PoC (Future War Simulator); 2 пустые/неполные позиции (Remote Access Control Center, ErikFreight). Категории пересекаются по смыслу: Radio Factory/Encoder одновременно являются самостоятельными и research-проектами; поэтому итоговые числа — классификация, а не взаимоисключающие арифметические корзины.

### 1.2 Дубли и границы

- `expoplatform/ai-event-assistant/recommendation-service` и `expoplatform/for_testing/recommendation-service` — копии Recommendation Service.
- `my/remote-dev` — рабочая копия DevLink-модуля, не отдельная портфельная позиция.
- `my/open_promin/mooving_pugach` — копия спецификации, не канонический Pugach-код.
- `my/militar/миллитар/static-moov` — частичный frontend-дубликат.
- `_reference/pugach` внутри JobPlace — reference-код, не автоматически текущая реализация JobPlace.

### Project Boundaries: JobPlace Analytic vs SPEKTR

Проверенная структура не даёт основания считать `job_place` и `news_forecast/docker_volumes/news_forecasting` одним Git-репозиторием: `git -C my/jobplace/job_place rev-parse --show-toplevel` возвращает `/home/nik/work/my/jobplace/job_place`, а `git -C my/jobplace/news_forecast` не возвращает Git root. При этом вложенный `my/jobplace/news_forecast/docker_volumes/news_forecasting` имеет собственный Git root `/home/nik/work/my/jobplace/news_forecast/docker_volumes/news_forecasting`.

`my/jobplace/job_place` содержит Django-приложение JobPlace, включая `manage.py`, `config/`, `news_readonly/` и приложения платформы. Его `config/db_router.py` маршрутизирует внешнюю news DB в read-only режим. Forecasting implementation (`src/forecasting`, `src/clustering`, `src/llm`, `src/vector`, `src/scheduler`) физически находится внутри отдельного вложенного forecasting Git root, а не внутри Django Git root.

Поэтому в базе сохранены две функциональные границы:

- **JobPlace Analytic** — Django-side integration/read-only boundary плюс связанный аналитический контекст; факт использования forecasting code как runtime-компонента Django в текущем проходе не установлен.
- **SPEKTR News Forecasting** — отдельный forecasting repository с ingestion, topic cascade, entities, embeddings, clustering, temporal links, Ollama и forecasting pipeline.

Общие технологии и возможный исторический workflow не доказывают общего Git root или двойного runtime. `docker_volumes` может быть operational naming/volume boundary, но по одной структуре каталогов нельзя утверждать, что Django импортирует этот код. Статус связи: **CODE VERIFIED** для отдельных roots и содержимого; **NOT VERIFIED** для прямого runtime-coupling между приложениями.

### 1.3 Исключения

SoftTeco projects, Cyber Police projects, Crypto-Chat Prototype, Telegram Corpus Analysis, Prozorro Scraper, CSV→Elasticsearch и Dell-only repositories исключены: на HP нет их исходного кода. Их описания в исторических документах не использовались как описание HP-проектов.

### 1.4 Источники

Обязательно проверены: `PROJECT_PORTFOLIO_REPORT_HP.md`, `PROJECT_PORTFOLIO_REPORT_HP_v2.md`, `MASTER_PROJECT_PORTFOLIO.md`, `AI_ENGINEERING_INTERVIEW_KNOWLEDGE_BASE_v1.md`, `SPEKTR_PUGACH_OLLAMA_TECHNICAL_AUDIT.md`, `PORTFOLIO_FINAL_CHECK.md`, `PORTFOLIO_FINAL_TECHNICAL_REVIEW.md`, `PORTFOLIO_REVIEW_BRIEF.md`, `PORTFOLIO_CROSS_NOTEBOOK_RECONCILIATION.md`. Все они присутствуют на HP.

Дополнительно использовались README, API contracts, deployment notes и технические документы внутри каталогов ExpoPlatform, Pugach, static-moov, DevLink и radio-проектов. Текущие проверки исходного кода зафиксированы также в `PROJECT_PORTFOLIO_REPORT_HP_v2.md`.

---

## 2. Self-Hosted LLM Engineering

### 2.1 Разделение типов inference

| Система | Local generative LLM | Local embeddings | Hosted/external |
|---|---|---|---|
| SPEKTR | Ollama Qwen 7B/14B; scheduled heavy model | Qwen3-Embedding-0.6B через Sentence-Transformers | нет для core pipeline |
| Mooving Pugach DIS | Ollama — offline alternative, не default | `qwen3-embedding:0.6b` через Ollama-compatible `/v1/embeddings` | OpenAI default для extraction/answering |
| static-moov | Ollama `qwen3:8b` для спорной speaker attribution | не является основным назначением проекта | legacy overlay не считать текущим |
| AI Event Assistant | нет local LLM | нет local embedding pipeline | OpenAI GPT-4o-mini |
| RAG Service | нет local generative model в проверенном generation path | Qwen3/BGE + sparse encoder | OpenAI LLM generation |
| Radio Encoder | нет generative LLM | sentence-transformers fine-tuned encoder | Hugging Face base model |

### 2.2 SPEKTR model routing

Сохранённая конфигурация описывает эволюцию `qwen2.5:32b` → `mistral:7b-instruct-q4_K_M` → `qwen2.5:7b-instruct-q4_K_M` как fast model; `qwen2.5:14b` — heavy model; отдельный scheduled path использует heavy Qwen3-family model согласно runtime configuration. Точное наличие модели на машине не равно её участию в pipeline.

Фактически проверенная роль fast model: topic-classification fallback, relation classification, summaries, explainers и часть JSON tasks. Heavy model используется для expensive post-merge deduplication, scenario/forecast card generation и analytical reports. Scheduled scripts могут выбирать отдельную модель; эту роль нужно подтверждать конкретной конфигурацией запуска.

### 2.3 Ollama runtime и hardware

По audit/config: Ollama слушает нестандартный `127.0.0.1:5000` или host `0.0.0.0:5000` через systemd service; GPU 0–1 отданы LLM, GPU 2 — embedding model. Это разделяет VRAM budgets. `OLLAMA_KEEP_ALIVE=-1` в systemd означает residency для соответствующего инстанса, но это не доказывает, что каждая модель всегда загружена.

`model_manager.ensure_only(model)` вызывает `keep_alive=0`, опрашивает `/api/ps`, делает до 4 проверок с задержкой 2 секунды и логирует contention, если лишняя модель не выгрузилась. Это подтверждено `src/llm/model_manager.py`.

### 2.4 Inference robustness

- `think=False` используется для Qwen3-family, чтобы рассуждающий блок не попадал в strict JSON output.
- `format=json` и `json_repair` закрывают malformed JSON, но не превращают модельный ответ в доказанный факт.
- retry policies используют ограниченное число попыток и exponential backoff; retryable HTTP classes отделены от permanent errors.
- synchronous Ollama/client calls выносятся в `asyncio.to_thread()` там, где это нужно, чтобы не блокировать event loop.
- persistent decision cache в PostgreSQL уменьшает повторные вызовы для одинаковых LLM decisions.
- heavy model может иметь fallback на fast model при невалидном JSON, но это должно быть явно отмечено в вызывающем pipeline.

### 2.5 Mooving Pugach local path

DIS использует Ollama-compatible embeddings endpoint, batch size 32, долгий timeout и retry для 429/5xx. Docker получает host Ollama через `host.docker.internal` и `extra_hosts`. Generative Ollama extractor — отдельный offline provider: native `/api/generate`, `stream=false`, `format=json`, `think=false`, `temperature=0`, `num_ctx=6144`; default provider остаётся OpenAI. Векторный индекс хранит model metadata; mismatch не должен проходить незаметно.

Qdrant index имеет model marker (point ID 0 в описанной реализации). File fallback хранит JSONL header с model name и выполняет in-memory cosine similarity; `MIN_SIMILARITY` ограничивает слабые результаты. Эти детали имеют `CODE VERIFIED`/`DOC VERIFIED` статус по audit и соответствующим модулям.

### 2.6 Что нельзя утверждать без дополнительных измерений

На HP не подтверждались заново latency, tokens/sec, VRAM usage, concurrent throughput и production availability. Размер quantization, GGUF format и точный context window нельзя переносить на все модели только из имени Ollama tag. Эксперименты и README фиксируют intended configuration, а не обязательно текущий runtime.

### 2.7 SPEKTR — model inventory, routing и конфликт источников

| Модель/тег | Роль | Evidence status | Комментарий |
|---|---|---|---|
| `qwen2.5:32b` | ранний MVP/эксперимент | HISTORICAL CONFIG VERIFIED | v1/audit описывают как слишком медленный вариант, не текущий fast path |
| `mistral:7b-instruct-q4_K_M` | промежуточный fast candidate | HISTORICAL CONFIG VERIFIED | историческая миграция, не считать текущей моделью |
| `qwen2.5:7b-instruct-q4_K_M` | fast/default pipeline | CURRENT CONFIG VERIFIED | `config/settings.py:ollama_model`; processing scripts и README подтверждают роль |
| `qwen2.5:14b` / `qwen2.5:14b-instruct-q4_K_M` | heavy/merge и надёжный JSON path | CURRENT CONFIG VERIFIED / HISTORICAL CONFIG VERIFIED | `OLLAMA_MERGE_MODEL` может быть пустым или заданным; README и session notes расходятся по точному тегу |
| `qwen3.6:latest` | scheduled heavy verification / retro experiment | CODE VERIFIED + DOC VERIFIED | `heavy_analysis.py`, `retro.py`, `forecasting.yaml`; не default fast model |
| `Qwen3-Embedding-0.6B` | local embedding | CODE VERIFIED | `src/models/embeddings.py`, 1024-dim, GPU setting |
| `intfloat/multilingual-e5-large` | прежний embedding / setup experiment | HISTORICAL CONFIG VERIFIED | `scripts/setup_models.py`; заменён Qwen3-Embedding без schema dimension change |

**Конфликт:** v1 обобщает `qwen2.5:14b` как текущий heavy, а текущий `settings.py` имеет `ollama_merge_model = ""`, при этом fallback в коде — `qwen2.5:7b`, а scheduled heavy code — `qwen3.6:latest`. Session notes также фиксируют drift: в разные моменты `.env` задавал 14B или qwen3.6. В v3 это не сводится к одному удобному значению: default fast — 7B; 14B — documented/current-capable merge path when configured; qwen3.6 — scheduled heavy path. Exact active `.env` is **NOT VERIFIED**.

#### Model routing table

| Task | Intended model | Status |
|---|---|---|
| keyword relevance fallback | fast 7B | CODE/DOC VERIFIED |
| relation classification | fast 7B | DOC VERIFIED; direct call path not re-audited here |
| routine cluster summary/explainer | fast 7B | DOC VERIFIED |
| post-merge dedup | merge model, historically 14B | DOC VERIFIED; active tag depends on config |
| scenarios and forecast cards | merge/heavy model | CODE VERIFIED; exact active model config unresolved |
| analytical report | merge/heavy or scheduled heavy | CODE/DOC VERIFIED; schedule/config distinction required |
| retro causal reranking | qwen3.6 optional/scheduled | CODE VERIFIED (`retro.py`) |

#### Schedule evidence

`config/forecasting.yaml` contains UTC times `02:00` and `13:30`; `src/scheduler.py` registers heavy verification jobs with those times, and `heavy_analysis.py` uses `qwen3.6:latest` fallback. Older v1/session material mentions 05:00/16:30 Kyiv, which is the same UTC schedule under the stated timezone. This proves configured schedule, not successful historical execution.

#### VRAM evidence

The configuration/docs describe GPU 0–1 for Ollama and GPU 2 for the Sentence-Transformers embedding model. `ensure_only()` unloads other models with `/api/generate`, `keep_alive=0`, polls `/api/ps` up to four times with two-second delay, and logs contention. `OLLAMA_KEEP_ALIVE=-1` appears in the historical systemd setup; session notes report that a pinned model once required `ollama stop`. These are configuration/operational notes, not a current measured VRAM profile.

### 2.8 Pugach / DIS — restored transport details

The DIS embedding adapter uses standard-library `urllib`, not a dedicated HTTP SDK, and calls an OpenAI-compatible `/v1/embeddings` endpoint. Existing notes specify batch size 32, timeout up to 600 seconds for slow CPU inference, three attempts with backoff `[2, 8]` seconds and retryable statuses `{429, 500, 502, 503, 504}`. These values are `DOC VERIFIED`/audit-derived and should be quoted as configured behavior, not measured throughput.

The native Ollama extractor posts to `/api/generate` with `stream=false`, `format="json"`, `think=false`, `temperature=0` and `num_ctx=6144`; timeout is documented as up to 1800 seconds for CPU-heavy extraction. `openai` remains the default provider in `adapters/extraction/__init__.py`; Ollama is an explicit offline alternative. Qdrant model metadata and JSONL fallback model header prevent silent embedding-model mixing.

### 2.9 Inference taxonomy

- **Local generative LLM:** SPEKTR Ollama Qwen paths; static-moov disputed attribution; Pugach offline extractor.
- **Local embedding model:** SPEKTR Sentence-Transformers Qwen3-Embedding; Radio Encoder; Pugach Ollama embeddings are local when endpoint is local.
- **Hosted OpenAI API:** AI Event Assistant, RAG generation, Pugach default extraction/answering, News Analyzer.
- **OpenAI-compatible endpoint:** Pugach `/v1/embeddings`; endpoint compatibility does not imply OpenAI-hosted service.
- **Local offline fallback:** Pugach Ollama provider and JSONL vector index.
- **Model gateway/runtime:** Ollama API plus systemd/Docker host routing; no generic “local AI” label should hide these distinctions.

---

## 3. ExpoPlatform

### 3.1 AI Event Assistant

**Задача:** conversational assistant по live event data в multi-tenant среде. **Роль:** AI/ML architecture, model/library selection, AI integration и техническое владение AI-направлением; конкретное авторство всей инфраструктуры отдельно не приписывается.

**Архитектура и data flow:**

`FastAPI/SSE → OAuth token → tenant resolution → per-database asyncpg pool → LangGraph StateGraph → classify → route → SQL/recommender tool → grounding/format → SSE response`.

`build_graph()` содержит nodes `classify`, `route`, `tool`, `format`; conditional edges возвращают pipeline к route для последовательности intents. `Checkpointer` держит `AsyncPostgresSaver`, но при отсутствии DSN сервис сознательно работает без persistence. `classify_node()` восстанавливает pending intents и превращает unreadable/invalid intent в fallback или clarification.

`PoolRegistry` реализует single-flight creation, LRU eviction, idle TTL, global connection budget и `command_timeout`. SQL builder всегда выбирает `id`, ограничивает результат `allowed_ids`, при relevance использует `array_position(scope, id)` до LIMIT и clamp-ит limit. Это код-подтверждённые safety/tenancy controls.

AMQP transport использует robust TLS connection, timeout, `happy_eyeballs_delay`, correlation IDs и passive queue declaration. Passive declaration предотвращает тихое создание ошибочной очереди. LLM не должен напрямую формировать SQL: intent/spec передаётся в детерминированный query builder.

**LLM/API:** GPT-4o-mini через `langchain-openai`; structured intent/entity extraction; SSE streaming. **Deployment:** Docker, AWS ECS/Fargate, ECR, ALB, CloudWatch, Secrets Manager, Bitbucket Pipelines — deployment claims из report/docs, production status не перепроверялся в этой сессии.

**Interview answer:** LangGraph выбран ради явного state machine и checkpoint boundary; безопасность SQL обеспечивается тем, что LLM выдаёт структурированные параметры, а SQL собирается registry-based builder-ом; tenant isolation основана на OAuth resolution и отдельных DB pools.

**Evidence:** `graph/build.py`, `graph/nodes/orchestrate.py`, `db/pool.py`, `recommender/transport.py`, `sql/builder.py`; `PROJECT_PORTFOLIO_REPORT_HP_v2.md`.

### 3.2 Recommendation Service

**Задача:** queue-based online recommendations для participants, exhibitors, sponsors, news, sessions, groups и products.

**Pipeline:** RabbitMQ request → feature store load/cache/sync → user profile extraction → candidate filtering → `ScoringEngine.calculate_batch()` → strict/business postprocessing → per-type results → merge/rank → response. Feature store is keyed by tenant/event and includes category distances, visibility rules, embeddings and scoring params.

**Scoring formula:**

1. For each user category find the closest candidate category in the symmetric upper-triangle distance matrix.
2. `effective = 1 / (1 + distance * distance_sensitivity)`; if sensitivity is zero, use binary threshold.
3. Exact distance 0 gets `effective * (1 + exact_match_bonus)`.
4. Aggregate by `mean`, `weighted_mean` or `max`; weighted weights are `coverage_weight ** i`.
5. Apply `1 + precision_penalty * (candidate_count - matched_count) / candidate_count`.
6. Scale by sigmoid, power or logarithmic method.

Empty candidates/user categories produce zero. Batch dispatch uses conventions for ID/category columns, not a universal schema. Strict matching groups user categories by parent; missing any required parent group sets score to zero. Custom filters/diversity/score-adjustment branches are marked placeholder in inspected postprocessor and must not be described as finished ML algorithms.

**Infrastructure:** Python, pandas/NumPy, PostgreSQL/pgvector, RabbitMQ/Amazon MQ, SQLAlchemy/SQLModel, FastAPI admin/Conductor, AWS ECS and Terraform. Production throughput and metrics are not remeasured here.

**Interview answer:** precomputed category distances keep online scoring cheap; per-event JSON/DB parameters allow tuning without changing algorithm code; strict matching is a hard constraint after candidate scoring, not merely a ranking bonus.

**Evidence:** `app/core/scoring_engine.py`, `app/services/recommender.py`, `app/services/postprocessor.py`, `app/models/feature_store.py`.

### 3.3 ExpoPlatform RAG Service

Three services: ingestion, retrieval and generation.

**Ingestion:** Confluence/Jira change detection → parse → hierarchical parent/child chunks → dense and sparse embeddings → Qdrant named vectors → PostgreSQL page/version metadata. DynamoDB lease lock prevents concurrent ingestion; heartbeat renews ownership and stale leases expire.

**Retrieval:** query embedding once → dense Qdrant search + sparse search → merge by chunk ID keeping highest score → parent/child deduplication → CrossEncoder reranking. The CrossEncoder is loaded local-files-only, applies sigmoid to logits, sorts and trims. Primary and secondary collections are reranked separately.

**Generation:** query analysis, retrieval client, context builder, OpenAI call and source postprocessing. Empty retrieval triggers LLM query expansion, parallel retrieval of variants, URL deduplication and relaxed-threshold retry. Caller/access policy filters internal-only material and enriches child results with parent context.

**Models:** configuration contains Qwen/BGE embedding variants; active model claims must be tied to current config, not catalog alone. Sparse encoder is fastembed/Qdrant model. Generation uses external OpenAI API. Context budget and reranking thresholds are configuration facts, not quality guarantees.

**Evidence:** `retrieval_service/retrieval/searcher.py`, `reranker.py`, `api/routes.py`, `generation_service/core/retrieval_client.py`, hierarchical chunker, batch indexer, ingestion lock.

---

## 4. Personal AI и JobPlace

### 4.1 MYKOLA AI

Personal conversational/assistant project under `my/garvis_mykola/mykola`. Existing report describes a local AI product with application logic and model integration, but this session did not re-audit its core modules. Treat detailed model/runtime claims as `DOC VERIFIED` or `NOT VERIFIED`; do not claim production quality metrics. Interview angle: integrating an AI capability into an application, separating provider configuration from domain logic, and validating behavior with fixtures.

### 4.2 AI Creative Evaluator

`my/ai-creative-evaluator-main` contains a creative/ad evaluation workflow, project plans, marketing materials and implementation code. The technical narrative is: input creative → feature/content analysis → model-assisted evaluation → structured feedback/report. Exact model routing, metrics and deployment state require deeper current-code verification. Use `CODE VERIFIED` only for specific modules inspected later; current base marks broad architecture `NOT VERIFIED`.

### 4.3 JobPlace Analytic / news forecasting

The available forecasting code under `my/jobplace/news_forecast/docker_volumes/news_forecasting` contains ingestion, source registry, normalization, topic filtering, embeddings, clustering, temporal links, argument maps and forecast/report stages. This overlaps technically with SPEKTR but is kept as a distinct repository/project boundary in the inventory.

Current JobPlace Django integration has a strong boundary: `config/db_router.py` routes `news_readonly` models to a separate DB, rejects writes and migrations into that DB, and blocks cross-database relations. `_reference/pugach` is not automatically accepted as current implementation.

### 4.4 JobPlace Workspace Platform

Multi-tenant workspace/project platform. Historical HP documentation describes separate platform DB and tenant PostgreSQL databases in one deployment, backend services, auth and workspace UI. Current repository exists, but this v2 does not claim detailed AI/ML behavior without a targeted code pass. Status: `DOC VERIFIED` for architecture context, `NOT VERIFIED` for exact model/provider usage.

### 4.5 RadarTerra

`my/тест/А2А, мсп` is a separate A2A/MCP-oriented project. Do not merge it with Zemelny. Existing documentation describes agent/tool communication and protocol experiments; exact agent graph, model and deployment should be presented as `DOC VERIFIED` unless directly linked to current files.

### 4.6 DevLink

`my/devlink` is a remote development/control product with protocol and server/client components. The engineering interview angle is authenticated command/control, permissions, remote gateway boundaries and explicit protocol design. `my/remote-dev` is a working copy/companion, not a second DevLink project.

### 4.7 Remote Access Control Center

`my/remote_access` is tracked separately from DevLink. It is an empty/incomplete repository in the HP inventory, so only the distinction and availability can be claimed. Implementation details are `NOT VERIFIED`.

### 4.8 ErikFreight

`my/тест/Eric_logistik` is present but recorded as an empty repository. No AI/ML implementation should be invented. Status `NOT VERIFIED`.

### 4.9 Zemelny

`my/земельный` is a separate Next.js/web project and is not RadarTerra. It is included because the repository is present on HP, but it is not an AI/ML-heavy system in the current evidence set. Treat framework/UI and domain functionality as repository facts; model usage, evaluation and production status are `NOT VERIFIED` without a targeted pass.

### 4.10 SignalFlow

`my/SignalFlow` is an additional HP repository outside the main historical portfolio. It is included in the inventory as a separate project, but this pass did not establish a complete AI/ML architecture. Use its README and current modules for follow-up; broad claims remain `NOT VERIFIED`.

### 4.11 Food Inventory Matching

`my/тз/food-inventory-task` is an additional implementation task, not a confirmed master-portfolio project. It is retained as a separate HP artifact and not merged with JobPlace or Recommendation Service. The current base does not claim production deployment, model quality or ownership beyond the existence of the task repository.

---

## 5. Militar / local AI systems

### 5.1 SPEKTR News Forecasting — detailed interview reconstruction

**Problem:** ingest heterogeneous news and messaging data, normalize it, detect relevant topics/entities, cluster events, connect clusters over time and generate analytical/forecasting artifacts. Status: end-to-end implementation exists; forecast quality, latency and production SLA are not confirmed.

#### Ingestion and sources

Sources include GDELT, MediaCloud and Telethon-based Telegram ingestion according to current scripts/config. Source registry and parsers normalize raw items, dates, URLs and source metadata. Docker Compose contains PostgreSQL with pgvector, Qdrant, app/admin components and cloudflared; Ollama runs as a host service.

#### Processing order

`raw ingestion → language/date normalization → source/content dedup → topic relevance → entity extraction/NER → embeddings → daily clustering → cross-day linking → temporal trends → argument map → scenarios/forecast cards/reports`.

The stages are intentionally not one undifferentiated “AI filter”: keyword rules give cheap high-precision decisions, NER creates structured entities, embeddings measure semantic proximity, and LLM is reserved for ambiguous or expensive reasoning.

#### Relevance cascade

`keyword_score()` counts configured multilingual keywords. `match_count >= min_relevant` returns definite `RELEVANT` without an LLM. A middle score (`>= min_probably_relevant`) enters the grey zone; `llm_classify()` calls the fast local model and accepts `RELEVANT` only when JSON says relevant and confidence is at least 0.6. Otherwise it returns `PROBABLY_RELEVANT`. Below the lower threshold it returns `NOT_RELEVANT`.

This is the interview explanation for definite YES / definite NO / grey zone: rules are deterministic and cheap; LLM handles semantic ambiguity; low-confidence LLM output does not silently become a definite positive.

#### Entities, embeddings and clustering

The current code separates entity extraction/normalization from topic classification. Embedding vectors are normalized; the inspected SPEKTR embedding module uses Qwen3-Embedding-0.6B, 1024 dimensions, local Sentence-Transformers path, `passage:` prefix, max text slice and batch encoding.

Daily cluster similarity is:

`0.5 * normalized cosine embedding + 0.3 * entity Jaccard + 0.2 * topic Jaccard`.

Exact same content hash or canonical URL can short-circuit to score 1.0. Cross-day temporal links combine embedding, entity, topic, strategic-track and transition signals; the exact weights are documented in the project audit and should be cited with the current module/config when answering.

#### Forecasting and analytical pipeline

Cluster summaries, relation classification, scenario generation, forecast card justifications, explainers, argument-map conclusions and reports are separated by model cost. Fast Qwen handles routine JSON/summary decisions; heavy Qwen handles post-merge dedup, scenarios and reports; scheduled heavy analysis can use a separate configured Qwen3-family model.

Post-clustering scripts build vector indexes, cross-day links, trends, argument maps and forecast cards. APScheduler/cron-like scripts define daily windows; exact scheduled times are configuration/documentation facts and should not be claimed as executed unless logs are available.

#### Storage and deployment

PostgreSQL stores raw/normalized items, entities, clusters, relations, forecasts and decision cache; pgvector stores item/cluster embeddings where configured. Qdrant stores `daily_clusters` and `argument_nodes` vector collections. Docker Compose defines app/database/Qdrant/admin/cloudflared; Ollama is outside Docker behind a custom systemd service. FastAPI and a static frontend expose clusters, trends, reports and maps.

#### Engineering decisions and limitations

- Rule-first filtering controls LLM cost and makes obvious decisions reproducible.
- Multi-signal clustering avoids relying on embedding cosine alone.
- Local LLM keeps sensitive processing on the machine but introduces VRAM/latency management.
- JSON repair/cache/retry improve robustness but do not guarantee semantic correctness.
- Current code does not by itself prove forecast calibration, human review quality, or production SLA.

**Evidence:** `src/topics/classifier.py`, `src/llm/model_manager.py`, `src/models/embeddings.py`, `src/clustering/similarity.py`, `src/vector/*`, `src/forecasting/*`, `config/*`, Compose/deployment files and specialized audit.

### 5.2 Mooving Pugach — DIS, MapForge, HSIS, OIS

**Architecture:** DIS (Doctrine Intelligence Service) handles document ingestion, extraction, embeddings, retrieval and answer composition. MapForge is a geospatial mission-map compiler. HSIS and OIS are documented service boundaries/stubs, not fully implemented services in the inspected tree. Remote-dev gateway and frontend are supporting components.

#### DIS retrieval

`document parsers → chunks/passages → embedding provider → Qdrant or JSONL fallback → source-filtered top-k retrieval → answer composition with references`.

Qdrant collection `doctrine_passages` uses cosine distance and payload metadata such as chunk/source/section/text. Embedding model name is stored in index metadata and mismatch is detected. File fallback performs in-memory cosine search and applies a minimum similarity.

Provider routing keeps hosted OpenAI as default and Ollama as explicit offline alternative. This distinction is critical: “supports Ollama” does not mean the default production pipeline is local.

#### Documents and offline inference

The offline extractor sends native Ollama `/api/generate` requests with structured JSON options, `think=false`, low temperature and explicit context window. Embeddings use an OpenAI-compatible Ollama endpoint, batching and retry. Docker reaches host Ollama through `host.docker.internal`.

#### MapForge

MapForge exposes a FastAPI/CLI geospatial compiler and uses GDAL, PROJ, rasterio/rioxarray, geopandas, shapely, pyproj and H3. It reads STAC/COG and related geospatial sources, performs windowed raster ingestion, geometry/CRS alignment, regional caching and package compilation. MapLibre frontend consumes generated artifacts. Retry/fallback exists in data adapters, but not every documented provider is guaranteed available.

#### Deployment and limits

Docker Compose, remote-dev gateway, frontend and Cloudflare Tunnel are deployment context. Qdrant uses a non-default port to avoid local conflicts. DIS tests are documented in project files, but README test counts are not treated as executed results; this session used `TESTS INSPECTED — NOT EXECUTED`.

**Interview answer:** separate DIS from MapForge because text intelligence and geospatial compilation have different data contracts and failure modes; keep embeddings model-aware because mixing vector spaces silently degrades retrieval; provide JSONL fallback for offline/degraded operation.

### 5.3 static-moov

Three independent projects must remain separate: static-moov is an analytics/artifact producer, Radio Embedding Factory consumes its canonical contract, and Radio Embedding Encoder trains/evaluates a model.

`radio_analytics.build.rebuild()` orders the build as canonical/frozen registry → scenes/entities → frequency groups → communication graph/groups → memberships/plays → report/invariants, then copies selected JSON artifacts to the frontend. The architecture is provenance-oriented and local/offline. Speaker attribution has L0–L3 rule/evidence/embedding/local-LLM layers; Ollama `qwen3:8b` is used for disputed cases, not every record. Frontend uses React/TypeScript/MapLibre. Invariant tests exist but were not run here.

### 5.4 Radio Embedding Factory

Factory is a dataset-preparation project, not the encoder. `build_units()` reads a versioned canonical artifact contract, preserves `no_turns_detected` episodes, creates raw/clean/normalized text, speaker attribution and bounded context windows, and records provenance/source IDs. It intentionally does not import Project 2 preprocessing code and does not silently drop unresolved/ambiguous attribution.

Milestone status from existing artifacts: canonical units and pair preparation exist; training and human-reviewed Gold Set are not proven complete. Optional training dependencies being declared does not prove they were used.

### 5.5 Radio Embedding Encoder

Encoder trains/evaluates a sentence-transformers model for noisy conversational Russian speech. `RadioEmbedder` exposes normalized `embed`, batch encoding, cosine-like dot-product similarity, corpus search and pair encoding. Training supports MultipleNegativesRankingLoss, TripletLoss, ContrastiveLoss and SoftmaxLoss. Base model is `DeepPavlov/distilrubert-base-cased-conversational` in documented experiments.

Experiment artifacts must be read cautiously: obsolete v1 metrics are not current evidence; current v2 metadata records that human review was not performed and semantic positives may be zero. Therefore improvement claims are not interview-safe as measured quality claims.

Do not claim ASR development. The radio projects start from noisy/incomplete existing transcripts; the engineering work is preprocessing, normalization, contextual units, pair construction, training and evaluation.

### 5.6 Delivery EDA / Forecast

Local Streamlit tool for delivery-count forecasting from DOCX logs. `python-docx` parsing → normalization → historical/current features → scikit-learn/joblib forecast → anomaly/new-recipient/category-shift explanation. No production deployment or reliability metrics are established.

### 5.7 News Analyzer

CLI OSINT/news analyzer using requests, BeautifulSoup/lxml, date/time normalization, batched OpenAI calls with delays and text report generation. Current HP code supports a practical ingestion-and-analysis utility; benchmark quality and deployment are `NOT VERIFIED`.

### 5.8 Gurnalu Secure Storage

Self-hosted document storage with hierarchical RBAC, versioning, SQLite/SQLAlchemy, React/TypeScript frontend and Docker/Nginx. Security implementation includes AES-GCM with 32-byte master key and unique 12-byte nonce, WebAuthn/passkey handling using `cbor2` plus `cryptography`, origin/CSRF checks, replay protection, rate limits and security headers. Backup uses SQLite online backup → tar → AES-256-GCM archive. These are code-verified mechanisms; security audit/penetration results are not established.

### 5.9 Future War Simulator

Unity 6/URP prototype with tutorial/scene foundation and specification for future robotics/sensor simulation and agent/MCP integration. The simulation itself is not implemented; do not describe it as a working simulator.

---

## 6. Cross-Project Technical Overview

### 6.1 Common architecture patterns

- **Deterministic shell around probabilistic models:** SQL builder, scoring engine, access filters, chunk metadata and strict matching keep model output bounded.
- **Cascade inference:** rules/NLI/keyword filters first, embeddings next, LLM only for ambiguous or expensive operations.
- **Model-aware vector stores:** embedding model name/dimension and collection metadata prevent silent mixed-model retrieval.
- **State and resource isolation:** tenant DB pools, per-event feature stores, GPU eviction and lease locks address concurrency and scarce resources.
- **Evidence-preserving data pipelines:** provenance IDs, version flags, source references and parent context are retained through processing.

### 6.2 Retrieval versus ranking

Dense/sparse retrieval finds candidates; CrossEncoder reranking changes order; threshold/access filtering decides what can be returned; parent enrichment restores context. In Recommendation Service, category distance scoring ranks candidates; strict matching is a hard post-filter. These are different systems and should not be conflated.

### 6.3 Evaluation maturity

Strongest evidence is executable unit/integration tests and stored benchmark artifacts. Several projects have tests or experiment JSON but they were not executed in this task. Production claims, latency, quality and user impact must be labeled `USER CONFIRMED`, `DOC VERIFIED` or `NOT VERIFIED`.

### 6.4 Security and privacy

Relevant controls include tenant DB separation, caller tokens/HMAC comparisons, internal-only content filtering, read-only DB routers, encrypted backups, WebAuthn, secret managers and local inference. Avoid claiming “secure” as an absolute property; describe the concrete control and its tested/untested status.

---

## 7. Technical Interview Index

### Architecture and orchestration

**Q: Why use a graph instead of a single LLM call?**  
Because the graph makes classification, routing, tools, checkpoints, retries and formatting explicit; deterministic nodes can enforce boundaries around probabilistic output.

**Q: How do you prevent LLM-generated SQL from becoming a security issue?**  
Do not allow free-form SQL. Parse structured intent into a registry-backed spec, validate entity/field/filter names, apply tenant/event scope and bind values as parameters.

**Q: How would you debug a multi-tenant pool leak?**  
Inspect pool registry cardinality, reserved connection budget, LRU/idle timestamps, single-flight locks and close paths; add per-tenant metrics without logging credentials.

### Retrieval and embeddings

**Q: Why hybrid dense+sparse retrieval?**  
Dense search handles semantic similarity; sparse search preserves exact names/terms. Merge and deduplicate before CrossEncoder reranking.

**Q: Why parent/child chunks?**  
Child chunks give precise ranking units; parent context gives enough surrounding meaning for generation.

**Q: What happens if the embedding model changes?**  
Record model/dimension metadata, reject or rebuild mismatched collections, and re-embed rather than mixing vector spaces.

### Local LLM operations

**Q: How do you keep two Ollama models from exhausting VRAM?**  
Evict non-target models with `keep_alive=0`, poll `/api/ps`, retry and log unresolved contention before heavy inference.

**Q: Why not call Ollama synchronously in an async API?**  
The call blocks; use a thread boundary or async HTTP client, bound concurrency and set timeouts/retries.

**Q: How do you handle malformed JSON?**  
Use schema/format constraints, `think=false` when needed, parse/repair as a recovery layer, validate semantics, and retry/fallback only within a bounded policy.

### Ranking and forecasting

**Q: Explain Recommendation scoring.**  
Best category match per user category → distance sensitivity → exact bonus → aggregation with decay weights → precision penalty → scaling; strict matching can later zero candidates missing required parent groups.

**Q: Why rule-first relevance filtering in SPEKTR?**  
It gives cheap reproducible definite decisions and reserves local LLM capacity for grey-zone semantic cases.

**Q: What is the clustering formula?**  
SPEKTR combines normalized embedding cosine, entity Jaccard and topic Jaccard with weights 0.5, 0.3 and 0.2; exact hash/URL matches can short-circuit.

### Delivery and ownership

**Q: What did you own?**  
AI/ML architecture, model and library selection, AI pipeline design, model integration and technical direction. Do not claim every backend or infrastructure component unless the repository evidence supports that specific ownership.

**Q: Which metrics can you defend?**  
Only metrics with execution logs, benchmark artifacts or user confirmation. A test count in README is not a passing test result; an experiment file is not evidence of a rerun.

---

## 8. Coverage, exclusions and gaps

| Проект | Категория | Есть в v1 | Есть в v2 | Текущая глубина | Проверенные источники | Evidence status | Основные пробелы |
|---|---|---:|---:|---|---|---|---|
| AI Event Assistant | основной проект | да | да | высокая | code, HP reports, v1/v2 | CODE VERIFIED + DOC | тесты не запускались |
| Recommendation Service | основной проект | да | да | высокая | scoring/recommender code, reports | CODE VERIFIED + DOC | Conductor не переаудирован полностью |
| ExpoPlatform RAG Service | основной проект | да | да | высокая | retrieval/ingestion code, v1/v2 | CODE VERIFIED + CONFIG | active deploy config needs proof |
| MYKOLA AI | основной проект | да | да | обзорная | inventory, v1, repository presence | DOC/NOT VERIFIED | core modules not rechecked |
| AI Creative Evaluator | основной проект | да | да | обзорная | repository docs/plans, v1 | DOC/NOT VERIFIED | metrics/model routing |
| JobPlace Analytic | основной проект | да | да | ограниченная | Django code, db router, reports | CODE VERIFIED for router; rest DOC | coupling to forecasting unclear |
| SPEKTR | основной проект | да | да | очень высокая | code, configs, audit, v1/v2 | CODE + CONFIG + DOC | active `.env`, quality metrics |
| JobPlace Workspace Platform | основной проект | да | да | обзорная | inventory, v1, repository | DOC/NOT VERIFIED | current architecture/model use |
| RadarTerra | основной project/research | да | да | обзорная | inventory, v1, repository | DOC/NOT VERIFIED | exact agent/runtime behavior |
| Zemelny | основной web project | частично | да | обзорная | master/report, repository | DOC/NOT VERIFIED | targeted code pass |
| DevLink | основной project | да | да | обзорная | README/protocol, inventory | DOC/NOT VERIFIED | current implementation depth |
| Remote Access Control Center | основной project in development | да | да | ограниченная | inventory, repository | NOT VERIFIED | empty/incomplete state |
| ErikFreight | основной project in development | да | да | минимальная | inventory, repository | NOT VERIFIED | empty/incomplete state |
| static-moov | основной project | да | да | высокая | build code, tests/docs, v1/v2 | CODE VERIFIED; tests not executed | invariant runtime not run |
| Radio Embedding Factory | основной research/data project | да | да | средняя | build code, contracts, v1 | CODE VERIFIED | later training/review milestones |
| Delivery EDA / Forecast | основной local tool | да | да | обзорная | inventory, v1, repository | DOC/NOT VERIFIED | algorithm/runtime details |
| News Analyzer | основной local tool | да | да | обзорная | inventory, v1, repository | DOC/NOT VERIFIED | quality/production |
| Gurnalu Secure Storage | основной security project | да | да | средняя | security code, v1 | CODE VERIFIED for mechanisms | security audit not run |
| Mooving Pugach | основной project | да | да | очень высокая | code, audit, v1/v2 | CODE + CONFIG + DOC | full MapForge operational run |
| Radio Embedding Encoder | основной research/training project | да | да | средняя | loader/train/eval, artifacts, v1 | CODE/CONFIG; metrics not executed | no human review |
| Future War Simulator | основной PoC | да | да | обзорная | Unity repo, v1 | DOC/NOT VERIFIED | simulation not implemented |
| SignalFlow | дополнительный HP repo | нет/частично | да | минимальная | repository/README | NOT VERIFIED | architecture not established |
| Food Inventory Matching | отдельное task-repo | нет/частично | да | минимальная | task repo, inventory | NOT VERIFIED | not portfolio project |

### Final completeness audit

- Dell-only projects are excluded from the main inventory.
- Coverage matrix содержит 23 отдельные строки — по каждой обнаруженной HP-позиции, без строки `остальные`.
- Категории инвентаризации теперь отделяют полноценные проекты, проекты в разработке, research/PoC, пустые репозитории и отдельное task-repo; термин «самостоятельная позиция» больше не означает одинаковую зрелость.
- JobPlace и SPEKTR разделены по фактическим Git roots и функциональному содержимому; прямой runtime coupling оставлен `NOT VERIFIED`.
- SPEKTR and Mooving Pugach are separate projects and have the deepest sections.
- static-moov, Radio Embedding Factory and Radio Embedding Encoder are separate.
- DevLink and Remote Access Control Center are separate.
- RadarTerra and Zemelny are not merged.
- Planned, placeholder, reference and production claims are labeled rather than silently promoted.
- Tests read but not executed are marked `TESTS INSPECTED — NOT EXECUTED`.
- The remaining gaps are deeper code verification for MYKOLA AI, AI Creative Evaluator, JobPlace Workspace, RadarTerra, DevLink, Delivery EDA, News Analyzer, SignalFlow and Food Inventory Matching, plus full MapForge operational validation. These are explicitly marked rather than presented as completed audits.

### v3 correction log

- Сохранены сильные разделы v2 по AI Event Assistant, Recommendation Service, RAG, SPEKTR, Pugach, static-moov, Factory и Encoder.
- Восстановлены из v1/audit конкретные model-routing details, `urllib`/`/v1/embeddings`, batch 32, timeout/retry/backoff, native `/api/generate`, `think=false`, `format=json`, `num_ctx`, GPU allocation и scheduled-model conflict.
- Расхождение scheduled model не замаскировано: код допускает `qwen3.6:latest`, merge config может быть 14B или пустым; active `.env` не подтверждён.
- v1, v2, reports, Master Portfolio и исходные репозитории не изменялись. В рамках задания не запускались тесты, benchmarks, приложения или внешние сервисы.

