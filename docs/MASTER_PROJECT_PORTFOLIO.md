# MASTER PROJECT PORTFOLIO

**Дата:** 2026-11-26  
**Версия:** 1.4  
**Источники:** `PROJECT_PORTFOLIO_REPORT.md` (Dell), `PROJECT_PORTFOLIO_REPORT_HP.md` (HP), `PORTFOLIO_FINAL_TECHNICAL_REVIEW.md`, `PORTFOLIO_CROSS_NOTEBOOK_RECONCILIATION.md`  
**Режим:** только чтение; репозитории не изменялись.

> **Как читать:** Подтверждённые факты помечены в тексте; при наличии оговорок — явно указан их источник. Поля «не зафиксировано» — реальные пробелы, а не ошибки. Открытые вопросы для ручной проверки собраны в заключительном разделе документа.

---

## Содержание

- [Группа 1: Commercial Experience — ExpoPlatform](#группа-1-commercial-experience--expoplatform)
  - [1.1 AI Event Assistant](#11-ai-event-assistant)
  - [1.2 Recommendation Service](#12-recommendation-service)
  - [1.3 RAG Service](#13-rag-service)
- [Группа 2: Commercial Experience — SoftTeco](#группа-2-commercial-experience--softteco)
  - [2.1 Court Transcript Classification](#21-court-transcript-classification-local-llms)
  - [2.2 Insurance RAG Bot](#22-insurance-rag-bot-poc)
  - [2.3 Logistics RAG Bot](#23-logistics-rag-bot-poc)
  - [2.4 Image QC Toolkit](#24-image-qc-toolkit)
  - [2.5 HR Bot on spaCy](#25-hr-bot-on-spacy)
  - [2.6 Tax-Law Corpus Prep](#26-tax-law-corpus-prep)
  - [2.7 Partner Directory Scraper](#27-partner-directory-scraper)
- [Группа 3: Personal AI Products](#группа-3-personal-ai-products)
  - [3.1 MYKOLA AI](#31-mykola-ai)
  - [3.2 AI Creative Evaluator](#32-ai-creative-evaluator)
  - [3.3 JobPlace Analytic](#33-jobplace-analytic)
  - [3.4 JobPlace Workspace Platform](#34-jobplace-workspace-platform)
  - [3.5 RadarTerra](#35-radarrerra)
  - [3.6 DevLink / Remote Access Control Center](#36-devlink--remote-access-control-center)
  - [3.7 ErikFreight](#37-erikfreight)
  - [3.8 Crypto-Chat Prototype](#38-crypto-chat-prototype)
- [Группа 4: Government / Public Sector — Cyber Police](#группа-4-government--public-sector--cyber-police)
  - [4.1 Telegram Corpus Analysis](#41-telegram-corpus-analysis)
  - [4.2 Prozorro Scraper](#42-prozorro-scraper)
  - [4.3 CSV → Elasticsearch](#43-csv--elasticsearch)
  - [4.4 Drone Research](#44-drone-research)
- [Группа 5: Militar](#группа-5-militar)
  - [5.1 SPEKTR News Forecasting](#51-spektr-news-forecasting)
  - [5.2 Radio Embedding Factory](#52-radio-embedding-factory)
  - [5.3 Delivery EDA / Forecast](#53-delivery-eda--forecast)
  - [5.4 static-moov](#54-static-moov)
  - [5.5 News Analyzer](#55-news-analyzer-osint)
  - [5.6 Gurnalu Secure Storage](#56-gurnalu-secure-storage)
  - [5.7 Mooving Pugach](#57-mooving-pugach)
  - [5.8 Radio Embedding Encoder](#58-radio-embedding-encoder)
  - [5.9 Future War Simulator](#59-future-war-simulator)
- [Исключённые элементы](#исключённые-элементы)
- [Сводный технологический профиль](#сводный-технологический-профиль)

---

# Группа 1: Commercial Experience — ExpoPlatform

> Три самостоятельных сервиса в рамках одного коммерческого опыта. Описаны исключительно по источникам HP.

---

## 1.1 AI Event Assistant

### Project Overview

Чат-ассистент для участников выставок и мероприятий. Принимает вопросы на естественном языке, определяет тенант и событие, подтягивает данные из клиентской БД и возвращает ответ через LLM-оркестрацию с SSE-стримингом. Ключевая идея: LLM извлекает оси запроса (intent, entity), а маршрутизацию, SQL и рендеринг выполняет детерминированный код — ID никогда не попадают в промпт.

### Context and Scope

- **Тип:** коммерческий проект, ExpoPlatform
- **Период:** апрель 2026 — сентябрь 2026 (git)
- **Статус:** Stage 1–3 реализованы; Stage 4 — ручное тестирование проведено; dev-деплой и production-деплой подтверждены
- **Важно:** README устарел и не отражает фактическое состояние

### My Role and Technical Ownership

Единственный AI Engineer, отвечавший за AI/ML-направление ExpoPlatform: проектирование AI/ML-архитектуры, выбор моделей и библиотек, интеграция AI-компонентов, технический контроль разработки.

Technical Ownership ≠ авторство каждой строки кода. Использование AI coding agents является нормальной частью процесса.

### Architecture

```
Client → FastAPI (SSE) → OAuth tenant resolution
         ↓
         Per-tenant connection pool (single-flight, LRU, idle expiry)
         ↓
         LangGraph StateGraph (AsyncPostgresSaver checkpoint)
         ↓
         Nodes: classify → route → tool_call → format
         ↓
         SQL module (parameterized, scoped by event_id + allowed_ids)
         ↓                        ↓
         Grounding check    AMQP RPC → Recommendation Service
```

- **Multi-tenant слой:** резолвинг тенанта по OAuth-токену, изолированные per-database пулы подключений с глобальным бюджетом соединений, кэшированная интроспекция схемы
- **LangGraph граф:** 4 ноды (classify, route, tool_call, format), conditional edges; state содержит `last_turn`, `pending`, `thread_id`; `AsyncPostgresSaver` для checkpointing
- **SQL-модуль:** параметризованные запросы, row-level scoping по `event_id` и `allowed_ids`, registry из 9 entity-типов включая Product, `run_query` / `run_count` / `run_distribution`
- **Grounding:** проверка, что отрендеренные LLM значения буквально содержатся в данных из БД — работает именно потому, что значения отрендерены детерминированным кодом
- **AMQP:** publish/await RPC через Amazon MQ (TLS), `correlation_id` → future, prefetch, таймауты и диагностика
- **SSE:** `StreamingResponse`, идемпотентность по `turn_id`, сериализация конкурентных ходов через asyncio lock

### AI/ML Technical Details

- **LLM:** GPT-4o-mini через `langchain-openai`; structured output для intent classification и entity extraction
- **Intent classes:** 6 классов (подтверждено по `graph/classify.py`)
- **Entity types:** 9 типов в `sql/registry.py` (включая Product)
- **Prompt engineering:** промпты вынесены в отдельные модули; grounding реализован как literal containment check
- **Стратегия:** LLM извлекает семантику запроса, детерминированный код принимает решения о маршрутизации и SQL — это защищает от prompt injection и SQL injection

### Technology Stack

| Технология | Назначение | Статус |
|---|---|---|
| Python 3.12 | Backend | подтверждено |
| FastAPI | HTTP + SSE | подтверждено |
| LangGraph | граф диалога, checkpointing | подтверждено |
| PostgreSQL | состояние сессий, checkpoint | подтверждено |
| OpenAI GPT-4o-mini | LLM | подтверждено |
| RabbitMQ / Amazon MQ | AMQP messaging | подтверждено |
| AWS ECS Fargate | deployment | подтверждено |
| Docker | сборка и локальный запуск | подтверждено |
| asyncpg, aio-pika, langchain-openai, pydantic, httpx, boto3 | дополнительно | подтверждено |
| CloudWatch, Secrets Manager, ECR | AWS observability | подтверждено |
| Bitbucket Pipelines | CI/CD | подтверждено |

**Terraform в этом репозитории отсутствует** (только в Recommendation Service).

### Implementation Details

- Реализованы Stage 1–3: multi-tenant auth/pools, LangGraph с checkpointing, SSE-стриминг, intent classification, entity queries, SQL-модуль, grounding, turn log, AMQP-интеграция с recommender
- Checkpointer sidecar в ECS не имеет volume (ограничение, зафиксировано в `aws/README.md`)
- 39 test-файлов, 704 test-функции; 928 тестовых случаев документированы в `doc/EP-42404_STATUS.md` для сборки `274e230`

### Results and Evaluation

- Dev deployment подтверждён для сборки `274e230` (dev ALB, operational logs)
- Production deployment подтверждён операционными логами (`Broker connection established`, `RECOMMENDER READY` в prod task), `ENVIRONMENT=production` в `aws/ecs-task-definition.json`, коммитом `5f4c8cb` («confirmed connected in prod logs»), и пользователем
- Количество тенантов, events, запросов, latency — не зафиксированы

### Deployment and Integrations

- AWS ECS Fargate, ECR, ALB, Secrets Manager, CloudWatch
- Dev и Production окружения подтверждены
- `ECS_MANUAL_SETUP.md` — ручные шаги; Terraform не используется
- Bitbucket Pipelines: CI/CD workflow

### Technical Challenges and Decisions

1. **SQL injection prevention:** LLM не генерирует SQL; вместо этого извлекает параметры, код собирает parameterized queries
2. **Grounding при LLM-ответах:** literal containment проверка работает только если значения отрендерены кодом из БД
3. **Multi-tenant connection budget:** single-flight + LRU + idle expiry предотвращают connection leak при росте тенантов
4. **AMQP over TLS SNI:** hostname verification, happy eyeballs, pre-resolve в IP ломает сертификат — зафиксировано в коде
5. **Turn idempotency:** `turn_id` + asyncio lock предотвращают дублирование при параллельных SSE-запросах

### Interview Preparation

**Ключевые темы:**
- LangGraph: `StateGraph`, conditional edges, `AsyncPostgresSaver`, thread_id, state schema
- Разница между «LLM выбирает tool» и «LLM извлекает оси, код маршрутизирует»
- Parameterized queries vs identifier injection, row-level scoping
- Grounding и почему literal containment работает только с детерминированно отрендеренными значениями
- AMQP RPC pattern: `reply_to`, `correlation_id`, exclusive queue
- ECS Fargate task definition vs service, ALB, health checks, Secrets Manager

**Возможные вопросы:**
- Как защитить SQL от prompt injection через LLM?
- Почему grounding реализован как literal containment, а не семантическая проверка?
- Как устроена изоляция тенантов на уровне БД?
- Как сериализуются concurrent turns?
- Почему не использовался Terraform для AEA?

### CV Description

**Русский вариант (основной)**  
AI-ассистент участников мероприятий для event-tech платформы. Единственный AI Engineer; отвечал за AI/ML-архитектуру. Реализовал LangGraph-оркестрацию с checkpointing на PostgreSQL, детерминированный SQL-роутинг с grounding, AMQP-интеграцию с сервисом рекомендаций, деплой на AWS ECS.  
Стек: Python, FastAPI, LangGraph, PostgreSQL, OpenAI GPT-4o-mini, RabbitMQ/Amazon MQ, AWS ECS.

**English version**  
**AI Event Assistant (Event-Tech Platform)**  
Role: AI Engineer (sole AI/ML lead, ExpoPlatform) | Apr 2026 – Sep 2026  
Built a multi-tenant conversational assistant for event attendees. Implemented LangGraph orchestration with PostgreSQL checkpointing, deterministic SQL routing with grounding, AMQP integration with a recommendation service, and AWS ECS deployment.  
Stack: Python, FastAPI, LangGraph, PostgreSQL, OpenAI GPT-4o-mini, RabbitMQ/Amazon MQ, AWS ECS.

---

## 1.2 Recommendation Service

### Project Overview

Queue-based inference-сервис: получает запрос по RabbitMQ, загружает и кэширует данные события, фильтрует кандидатов по видимости/правам/бизнес-правилам, считает similarity по категориям, применяет штрафы и ранжирует. Перед inference — Conductor, который маршрутизирует запросы и управляет жизненным циклом ECS-задач.

### Context and Scope

- **Тип:** коммерческий, ExpoPlatform
- **Период:** июль 2025 — август 2026 (git)
- **Статус:** реализован; production-трафик подтверждён [USER CONFIRMED]; временны́е характеристики (обновление ~30 с, выдача 0.3–2 с) — по подтверждению пользователя; общий объём запросов, QPS и распределение нагрузки численно не зафиксированы
- **Роль:** единственный AI Engineer, отвечавший за AI/ML-направление ExpoPlatform; полная ответственность за AI/ML-архитектуру — online recommender, scoring pipeline, embedding-синхронизацию, feature store, выбор подходов и интеграцию. Архитектурные AI/ML-решения проходили обычный engineering review с Tech Lead. [USER CONFIRMED]

### Architecture

- **Conductor:** FastAPI admin API + RabbitMQ consumer; маршрутизация (passthrough / per-event hot queue / cold queue), canary-процент, запуск/остановка Fargate-задач на время события, Prometheus-метрики
- **Online Recommender:** worker на `pika`, репозитории категорий/эмбеддингов, кэш события, preprocessor → scoring → postprocessor
- **Scoring:** category-overlap similarity + настраиваемые параметры; `pgvector` для эмбеддингов категорий; OpenAI embeddings
- **Data:** PostgreSQL (SQLAlchemy/SQLModel), DuckDB/Pandas для аналитики/бенчмарков
- **Infra:** Terraform-модули (AmazonMQ, ECS, ECR, NLB, Route53, CloudWatch, IAM, Lambda, S3, SSM); Docker Compose; Bitbucket Pipelines
- **Tools:** Streamlit diagnostics, async load-testing, integration testing suite

### AI/ML Technical Details [CODE VERIFIED]

**ScoringEngine [CODE VERIFIED: `scoring_engine.py`]**

Центральный ML-компонент: вычисляет score между user и кандидатами на основе категорий.

```
ScoringEngine(params: dict, distance_matrix: {(cat1, cat2): float})

_calculate_single(user_cats, candidate_cats):
  → per user-cat: лучший match из candidate_cats по distance
  → apply_distance_sensitivity(): 1/(1+distance×sensitivity) | binary threshold
  → apply_exact_match_bonus(): multiply by (1+bonus) если distance=0
  → effective_scores[] → aggregate_scores() → apply_precision_penalty() → scale()

calculate_batch(): vectorized via pandas apply
```

Обязательные параметры `ScoringParams` (хранятся как JSONB в PostgreSQL):
- `distance_sensitivity` — крутизна функции дистанции
- `exact_match_bonus` — бонус за точное совпадение категории
- `coverage_weight` — вес покрытия (доля категорий с матчем)
- `precision_penalty` — штраф за лишние категории кандидата
- `aggregation_method` — `weighted_mean` / `mean` / `max`
- `distance_threshold` — порог для binary threshold режима
- `score_scale` — метод нормализации финального score

Три метода масштабирования (все нормализуют в [0, 1] через теоретический max/min):
- **sigmoid**: S-кривая, мягкая нормализация
- **power**: `normalized ^ exponent`, подчёркивает различия
- **logarithmic**: логарифмическое сжатие

Веса в aggregation: экспоненциальное затухание `[1.0, w, w², w³, ...]` через `calculate_weights()`

Category distance matrix: `get_distance()` — симметричный lookup в upper-triangle матрице `{(cat1, cat2): float}`

**FeatureStoreManager [CODE VERIFIED: `feature_store.py`]**

```
FeatureStoreManager
  cache: {(tenant_name, event_id): EventFeatureStore}
  per-event locks + global lock (thread-safe)
  background cleanup thread (memory eviction)

EventFeatureStore.load():
  users, exhibitors, visitors, sponsors, news, sessions,
  groups, products, category_distances, bm_filters,
  scoring_params, incremental sync via data_sync_state
```

**ScoringParams [CODE VERIFIED: `database.py`, `data_loader.py`]**
- Таблица `recommendation_service.scoring_params`
- Поля: `id`, `event_id`, `parameters` (JSONB), `updated_timestamp`
- `load_scoring_params()`: загружает последний по `event_id`; **создаёт defaults если не существует**
- Конфигурация scoring специфична для каждого события; изменяется без деплоя

**BMFilter [CODE VERIFIED: `database.py`, `data_loader.py`]**
- Таблица `bm_filters`: `from_type`, `to_type`, `from_filters` (JSON), `to_filters` (JSON)
- `load_bm_filters()`: валидирует JSON-формат; возвращает `[]` если не настроено
- Используется для блокировки рекомендаций между определёнными типами сущностей

**RecommenderService.recommend() — 5-шаговый pipeline [CODE VERIFIED: `recommender.py`]**
1. feature store → загрузить данные события (кэш)
2. user data → профиль пользователя
3. рекомендации per entity type (exhibitors, visitors, sponsors, sessions, etc.)
4. merge + rank (ScoringEngine.calculate_batch())
5. response (несколько entity-типов в одном запросе)

### Technology Stack

Python 3.12, RabbitMQ/Amazon MQ, PostgreSQL + pgvector, FastAPI, AWS ECS Fargate, **Terraform** (IaC — здесь, в отличие от AEA), OpenAI embeddings, Pandas/NumPy, SQLAlchemy/SQLModel, DuckDB, Prometheus, boto3, Streamlit, testcontainers.

### Results and Evaluation

Реализован queue-based online recommender с ранжированием по нескольким категориям. Conductor, diagnostics, load-testing и integration tests реализованы.

**Production deployment [USER CONFIRMED]:**
- Сервис работал с production-трафиком на действующих мероприятиях
- Инфраструктура: AWS ECS Fargate + AWS Load Balancer
- Горизонтальное масштабирование через добавление ECS tasks при увеличении нагрузки
- Обновление/пересчёт рекомендаций: ~30 секунд
- Выдача рекомендаций после пересчёта: 0.3–2 секунды

### Technical Challenges and Decisions

1. **ScoringParams как per-event JSONB:** параметры scoring настраиваются отдельно для каждого события без деплоя — позволяет тюнинг непосредственно перед мероприятием без релиз-цикла
2. **FeatureStore in-memory vs on-demand:** горячие данные события кэшируются в RAM для low-latency inference; background cleanup eviction предотвращает утечку памяти после завершения события
3. **Три метода scale:** sigmoid для мягкого ранжирования, power для подчёркивания различий, logarithmic для сжатия outliers — выбор per-event через ScoringParams
4. **Exponential decay weights в aggregation:** первые категории пользователя (вероятно более точные) весят больше, чем хвостовые
5. **category distance matrix + upper-triangle:** симметричный lookup O(1) без хранения обеих симметричных пар
6. **BMFilter для business rules:** блокировка нежелательных рекомендаций (например, организатор не рекомендуется спонсору) без изменения scoring-логики

### Interview Preparation

**Ключевые темы:**
- ScoringEngine: distance sensitivity, exact match bonus, coverage vs precision tradeoff
- Три метода масштабирования: когда использовать sigmoid vs power vs log
- FeatureStoreManager: thread safety (per-event lock + global lock), lazy loading, background eviction
- ScoringParams как JSONB в PostgreSQL: зачем, как меняется без деплоя
- RecommenderService.recommend(): multi-entity-type в одном запросе
- Conductor: маршрутизация очередей, canary, запуск/остановка ECS tasks

**Возможные вопросы:**
- Как реализован thread-safe доступ к feature store при concurrent RabbitMQ worker?
- Как работает precision penalty и зачем она нужна?
- Как category distance matrix строится и обновляется?
- Почему exponential decay для весов категорий, а не uniform?

### CV Description

**Русский вариант (основной)**  
AI/ML-архитектура онлайн-рекомендательной системы на базе очередей для event-platform. Единственный AI Engineer; отвечал за AI/ML-направление ExpoPlatform. Разработан online-рекомендатор с настраиваемым per-event ScoringEngine (sigmoid/power/log масштабирование, JSONB параметры), in-memory FeatureStore, RabbitMQ consumer flows, синхронизацией эмбеддингов. Система работала на production-трафике с горизонтальным масштабированием через ECS tasks.  
Стек: Python, RabbitMQ/Amazon MQ, PostgreSQL, pgvector, FastAPI, AWS ECS, Terraform.

**English version**  
**Real-Time Event Recommendation Platform**  
Role: AI Engineer (sole AI/ML lead, ExpoPlatform) | Jul 2025 – Aug 2026  
Designed AI/ML architecture for queue-based recommender: event data loading, scoring, and ranking. Built RabbitMQ consumer flows, embedding sync. Deployed to production with horizontal ECS task scaling; recommendation refresh ~30 s, serving latency 0.3–2 s.  
Stack: Python, RabbitMQ/Amazon MQ, PostgreSQL, pgvector, FastAPI, AWS ECS, Terraform.

---

## 1.3 RAG Service

### Project Overview

Три независимых сервиса: ingestion (Confluence → parse → chunk → embed → index), retrieval (hybrid search: dense + sparse BM42 + cross-encoder rerank), generation (query analysis → retrieval → context building → LLM answer → source attribution). Retrieval доступен только внутри VPC; публичная точка входа — generation service.

### Context and Scope

- **Тип:** коммерческий, ExpoPlatform
- **Период:** февраль 2026 — август 2026 (git)
- **Статус:** реализован; метрики качества не подтверждены
- **Роль:** единственный AI Engineer, отвечавший за AI/ML-направление ExpoPlatform; полная ответственность за архитектуру всех трёх сервисов (ingestion, retrieval, generation), выбор AI-компонентов (embedding, reranking, retrieval, generation pipeline) и интеграцию в общую систему. [USER CONFIRMED]

### Architecture

```
Ingestion Pipeline
  ConfluenceClient (per root_page) → ChangeDetector (PostgreSQL: version + timestamp)
  → DocumentPipeline._process_page()
      1. confluence_parser.parse_page()
      2. HierarchicalChunker.chunk_page()  ← 3 стратегии по page_type
      3. mark access level (internal_only, confluence_section_id)
      4. EmbeddingGenerator.generate_embeddings()  ← dense + sparse
      5. BatchIndexer.index_page() → Qdrant

Retrieval Service
  _search_sync() — 7-шаговый pipeline:
    1. Validate caller (internal/external/universal) + hmac.compare_digest token
    2. Embed query (precomputed, shared across collections)
    3. HybridSearcher.search() — primary collection
    4. HybridSearcher.search() × N (ThreadPoolExecutor) — additional collections
    5. Reranker.rerank_split() — primary и secondary раздельно
    6. score_threshold + re-filter internal_only для external callers
    7. Enrich child chunks с parent context (fetch_parent)

Generation Service
  QueryAnalyzer.is_historical_query()  ← NLI с LLM-fallback
  → RetrievalClient.retrieve()         ← query expansion при пустых результатах
  → ContextBuilder.build_context()     ← текущие/исторические с метками
  → LLMCaller.generate() / generate_stream()
  → PostProcessor (uncertainty markers, sources, disclaimers)
```

- **Ingestion:** Confluence API, hierarchical parent/child chunks, embeddings активной моделью, Qdrant + PostgreSQL (версии страниц), DynamoDB-лок
- **Retrieval:** FastAPI, Qdrant (dense + sparse), BM42, cross-encoder reranking, parent context для child chunks
- **Generation:** FastAPI, query analysis, context builder, LLM caller (OpenAI), post-processing, source attribution; stateless
- **Models:** Qwen3-Embedding-4B (dim 2560, активная), BAAI bge-m3 и 7 других в config; sentence-transformers/torch
- **Security:** caller-based service tokens (internal/external/universal), internal/external caller separation, `allowed_root_pages` scoping, OAuth end-user context
- **Infra:** Docker Compose, AWS VPC, Secrets Manager, Bitbucket Pipelines, Terraform-модули

### AI/ML Technical Details [CODE VERIFIED]

**Embedding Model**
- Активная: `Qwen3-Embedding-4B` (путь из config.json), размерность 2560 [CONFIG VERIFIED]
- Dense: `SentenceTransformer(model_path, trust_remote_code=True, cache_folder=models_dir)`, `normalize_embeddings=True` [CODE VERIFIED: `embedding_generator.py:44,88`]
- Sparse: `SparseTextEmbedding("Qdrant/bm42-all-minilm-l6-v2-attentions")` через fastembed [CODE VERIFIED: `embedding_generator.py:14,58`]
- Результат `generate_embeddings()`: `chunk['vector']` (dense) + `chunk['sparse_vector'] = {indices, values}` [CODE VERIFIED: `embedding_generator.py:111-114`]
- 9 моделей в конфиге: bge-large(1024), Qwen3-0.6B(1024), Qwen3-4B(2560), Qwen3-8B(4096), bge-m3(1024), bge-base(768), e5-base(768), bge-small(512), e5-small(384) [CONFIG VERIFIED]

**Hierarchical Chunking [CODE VERIFIED: `hierarchical_chunker.py`]**
- 3 стратегии по `page_type`:
  - `navigation`: один parent-chunk с anchor-текстами ссылок
  - `small` (<100 токенов): parent + optional child если <30 токенов
  - `large`: `_chunk_large_page()` — split по h2/h3 секциям → `_create_child_chunks()` → `_merge_small_chunks()`
- `_merge_small_chunks()`: объединяет с следующим если combined ≤ `child_max_tokens` (150), иначе помечает 'tiny'
- Chunk dict: id, page_id, version, level (parent/child), parent_id, chunk_type, text, `text_for_embedding`, breadcrumbs, section_path, url, internal_only, confluence_section_id

**Change Detection [CODE VERIFIED: `change_detector.py`]**
- PostgreSQL-based: сравнение `version` + `last_updated` timestamp
- `detect_changes()` → `{new, updated, deleted, unchanged}`
- `get_pages_to_process()` → `{to_index, to_reindex}`, optional `limit`

**Hybrid Search [CODE VERIFIED: `searcher.py`]**
- `HybridSearcher.search()`: embed query → `_build_filter()` → `_dense_search()` ‖ `_sparse_search()` → `_merge_results()`
- `_build_filter()`: conditions: `is_deleted=False`, `is_current=True` (если не historical), `internal_only=False` (если external), `confluence_section_id in allowed_root_pages`
- `_merge_results()`: dedup по id (best score) → sort → `_deduplicate_parent_child()`
- `_deduplicate_parent_child()`: если child и его parent оба в результатах — удаляет тот, у которого score ниже [CODE VERIFIED: `searcher.py:269-297`]
- Параметры из config: `top_k_dense=20`, `top_k_sparse=20`, `score_threshold=0.4` [CONFIG VERIFIED]
- Поиск: `NamedVector(name="dense")` и `NamedSparseVector(name="sparse")` в Qdrant

**Reranking [CODE VERIFIED: `reranker.py`]**
- `CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")` [CONFIG VERIFIED]
- `rerank()`: пары `[query, text]` → `model.predict()` → **`torch.sigmoid()`** → sort → top_k
- `rerank_split()`: раздельно для primary и secondary collections, `top_k=3` [CONFIG VERIFIED: config.json top_k_rerank=5, но в routes вызывается с top_k=3]

**Query Analysis [CODE VERIFIED: `query_analyzer.py`]**
- `is_historical_query()`: NLI-модель `cross-encoder/nli-MiniLM2-L6-H768`
- Гипотеза: "This question asks about past or historical behavior."
- score ≥ 0.7 → True; score < 0.5 → False; 0.5–0.7 → LLM fallback (GPT-4o-mini)
- Порог `nli_threshold=0.7` [CONFIG VERIFIED]

**Context Building [CODE VERIFIED: `context_builder.py`]**
- Раздельная обработка current и historical chunks
- `[CURRENT]` / `[HISTORICAL]` метки в блоках
- Бюджет: `max_context_tokens=2000` [CONFIG VERIFIED]; эвристика **1 token ≈ 4 chars**
- Формат блока: `[Source]: Title | section_path\ntext`

**Retrieval Client [CODE VERIFIED: `retrieval_client.py`]**
- Query expansion fallback: при пустых результатах — повторный запрос с `expansion_variants=2`
- Relaxed threshold retry при пустом ответе
- `SLOW_RETRIEVAL_THRESHOLD=7.0s`, `RETRIEVAL_TIMEOUT=90.0s`

**Post-Processing [CODE VERIFIED: `post_processor.py`]**
- Uncertainty markers: "i'm not sure", "i don't know", "i cannot find" и др.
- Sources: top 5 уникальных по URL из current-результатов
- Disclimer при исторических запросах; disclaimer при медленном retrieval

**Access Control / Security**
- 3 типа caller: `internal` / `external` / `universal`; токены через `hmac.compare_digest` (constant-time)
- Internal callers: полный доступ включая `internal_only=True` chunks
- External callers: только `internal_only=False` + `allowed_root_pages` scope
- Qdrant proxy: whitelist разрешённых путей, readonly mode
- 6 internal root pages, 3 external root pages [CONFIG VERIFIED]

**LLM Configuration [CONFIG VERIFIED: config.json]**
- Model: `gpt-4o-mini`, `max_context_tokens=2000`, `history_window=10`
- `expansion_variants=2`, `max_clarify_turns=2`

### Technology Stack

Python 3.12, FastAPI, Qdrant, PostgreSQL, Confluence API, Sentence-Transformers/Torch, fastembed (BM42), OpenAI API (gpt-4o-mini), Docker Compose, AWS (VPC, Secrets Manager, ECS), Terraform, asyncpg, trafilatura/BeautifulSoup, DynamoDB.

### Technical Challenges and Decisions

1. **Hierarchical chunking vs flat:** parent/child структура позволяет reranker работать с child (точный) и fetchить parent (контекст) — balance точности и полноты
2. **Dense + sparse (BM42) hybrid:** dense-поиск плохо работает с точными ключевыми словами; BM42 от Qdrant — IDF без полного инвертированного индекса, работает через attention weights
3. **Отдельный rerank_split для primary/secondary:** при смешивании разных knowledge-domains можно потерять релевантные результаты из меньшего домена; раздельный reranking сохраняет баланс
4. **NLI + LLM двухступенчатый classifier:** NLI дешевле и быстрее, покрывает >70% случаев; LLM только в зоне неопределённости (0.5–0.7) — экономия токенов при сохранении качества
5. **internal_only flag per chunk vs per collection:** позволяет иметь одну Qdrant-коллекцию для разных каналов доступа, а не множить коллекции
6. **Precomputed query embedding:** embed query один раз, переиспользовать для primary + N additional collections в параллельном поиске
7. **`_deduplicate_parent_child()`:** без дедупликации один и тот же контент появлялся бы дважды — как child (точный) и как parent (контекст уже включён в child)

### Interview Preparation

**Ключевые темы:**
- Hierarchical chunking: 3 стратегии, merge logic, зачем parent/child, как fetchить parent при enrichment
- Hybrid search: dense (cosine, Qwen3) + sparse (BM42 через fastembed attention weights), merge по best score, dedup parent/child
- Reranking: CrossEncoder + `torch.sigmoid()`, почему sigmoid, `rerank_split` vs single rerank
- Query analyzer: NLI двухуровневый threshold, зачем LLM fallback в зоне неопределённости
- Context budget: 1 token ≈ 4 chars эвристика, current/historical разделение, 2000-токенный бюджет
- Access control: 3 caller-типа, constant-time token comparison (`hmac.compare_digest`), allowed_root_pages scoping
- Change detection: PostgreSQL version + timestamp, force_reindex для смены embedding-модели

**Возможные вопросы:**
- Почему Qwen3-Embedding-4B, а не bge или e5?
- Как работает BM42 от Qdrant в отличие от BM25?
- Почему `torch.sigmoid` на CrossEncoder scores, а не raw logits?
- Как устроена поддержка исторических запросов при stateless generation service?
- Почему parent/child chunking вместо просто маленьких chunks?

### CV Description

**Русский вариант (основной)**  
AI/ML-архитектура RAG Knowledge Assistant для корпоративной базы знаний. Единственный AI Engineer; отвечал за AI/ML-направление ExpoPlatform. Построил generation pipeline и гибридный retrieval (dense + BM42 + cross-encoder reranking через Qdrant) для Confluence-based RAG с привязкой источников.  
Стек: Python, FastAPI, Qdrant, PostgreSQL, Sentence-Transformers, OpenAI, Docker, AWS.

**English version**  
**Enterprise RAG Knowledge Assistant**  
Role: AI Engineer (sole AI/ML lead, ExpoPlatform) | Feb 2026 – Aug 2026  
Designed AI/ML architecture for a Confluence-based RAG service. Built generation pipeline and hybrid retrieval (dense + BM42 + cross-encoder reranking over Qdrant) with grounded source attribution.  
Stack: Python, FastAPI, Qdrant, PostgreSQL, Sentence-Transformers, OpenAI, Docker, AWS.

---

# Группа 2: Commercial Experience — SoftTeco

> Проекты выполнены в рамках работы в компании SoftTeco. Источник: `PROJECT_PORTFOLIO_REPORT.md` (Dell).

---

## 2.1 Court Transcript Classification (Local LLMs)

**Формат:** Полноценный проект | **Приоритет для CV:** Высокий

### Project Overview

Система классификации абзацев судебных стенограмм на три класса: `legal_question`, `legal_answer`, `other`. Задача — автоматизировать черновик протокола. Классификатор работает локально (Ollama) без внешних API. Гибридный подход: эмбеддинги + правила + LLM-верификация.

### Context and Scope

- **Тип:** SoftTeco, заказчик legal-tech (Verbit)
- **Период:** февраль — март 2025 (git: 28 фев – 11 мар; архивы и упаковка до 2 апр)
- **Git:** 72 коммита; 22 — твои (тесты, слияние меток, структура репозитория)
- **Статус:** завершён, контейнеризован; репозиторий на машине Dell (`_softeco/legal_project_classification`)

### My Role and Technical Ownership

AI/ML-часть — твоя (подтверждено твоим правилом). 22 из 72 коммитов.

### Architecture

Итоговый пайплайн:
```
main.py (CLI, Docker) → preproc.py (слияние абзацев) 
→ local_classifier.py (LangGraph граф)
   ├── эмбеддинги кандидатов (nomic-embed-text, cosine similarity)
   ├── контекстное окно
   └── LLM double-check (опционально)
→ metric_calculation.py (accuracy, precision/recall, F1)
```

Ранний этап (GPT-3.5 через LangChain): скользящее окно, варианты с перекрытием, разметка `Events_Tagging_Anon.xlsx`.

### AI/ML Technical Details

- Классификатор не обучается — inference через эмбеддинги + правила + LLM
- Эмбеддинги: `nomic-embed-text` через Ollama; cosine similarity к прототипам классов
- LLM: `qwen2.5:7b`, `smollm2:1.7b` через Ollama
- Метрики: accuracy, precision/recall, F1 (micro/macro/weighted) через scikit-learn

### Technology Stack

Python, LangChain, LangGraph, Ollama (qwen2.5:7b, smollm2, nomic-embed-text), cosine similarity, scikit-learn, Docker; OpenAI GPT-3.5 (ранние версии). `langsmith` — только зависимость.

### Results and Evaluation

- F1 = **0.886** — из README, раздел «Model Performance» (коммит коллеги `4fe35701`, 10 мар 2025)
- 7 пар файлов «стенограмма + авторы»; значения 0.809 – 0.929
- **Ограничение TC-1:** тип усреднения (micro/macro/weighted) не указан; конфигурация LLM не задокументирована; `output/` пуст; независимого подтверждения нет. **Репозиторий проекта на текущем ноутбуке HP не обнаружен; метрика F1 = 0.886 подтверждена только материалами Dell.**
- Формулировка: «Average F1 0.886 (per project README, 7 transcript pairs; averaging type and LLM not specified)»

### Technical Challenges and Decisions

- Сравнение LLM-классификации (GPT-3.5) и гибридного подхода (embeddings + rules + local LLM)
- Контейнеризация для offline-выполнения без внешних API
- Разметка и слияние данных из нескольких форматов

### Interview Preparation

- Объясни LangGraph граф: какие ноды, как conditional edges работают с double-check
- Почему local LLM вместо API: privacy, cost, offline
- Как работает hybrid classification: embeddings как feature для rule-based routing + LLM confirmation
- F1 = 0.886: что именно измеряется, какие ограничения

### CV Description

**Русский вариант (основной)**  
Пайплайн классификации абзацев судебных стенограмм (legal_question / legal_answer / other) на базе LangGraph, локальных эмбеддингов и Ollama LLM. Средний F1 0.886 (по README проекта, 7 пар стенограмм; тип усреднения не указан).  
Стек: Python, LangChain, LangGraph, Ollama (Qwen2.5), nomic-embed-text, scikit-learn, Docker.

**English version**  
**Court Transcript Paragraph Classification (Local LLMs)**  
Role: AI/ML Engineer | Feb–Mar 2025  
Pipeline merging court transcripts and classifying paragraphs into legal_question / legal_answer / other using LangGraph, local embeddings, and an Ollama-hosted LLM. Average F1 0.886 (per project README, 7 transcript pairs).  
Stack: Python, LangChain, LangGraph, Ollama (Qwen2.5), nomic-embed-text, scikit-learn, Docker.

---

## 2.2 Insurance RAG Bot (PoC)

**Формат:** Компактный проект | **Приоритет для CV:** Средний

### Project Overview

Многоязычный (EN/AR) чат-бот для страховой компании Персидского залива: отвечает на вопросы по FAQ и сайту, ведёт диалог по подаче страхового случая, читает текст с изображений через OCR.

### Context and Scope

- **Тип:** SoftTeco, PoC для тендера (RFX)
- **Период:** 18–20 марта 2025
- **Статус:** PoC реализован; production deployment **не подтверждён** (TC-3: нет Docker/CI/AWS; Flask `debug=True`; единственный след — демо-адрес в git-версии фронтенда)

### Architecture

Flask API: `/chat` (langdetect → FAISS top-3 → GPT-3.5 с контекстом и историей), `/ocr` (Tesseract). Индексация: `.docx` FAQ + веб-страницы → чанкинг → OpenAI embeddings → FAISS. Лог диалогов в CSV. Frontend React/Vite (shadcn).

### Technology Stack

Python, Flask, LangChain, OpenAI API (chat + embeddings), FAISS, Tesseract (pytesseract), langdetect, React, Vite. Docker не найден.

### CV Description

**Русский вариант (основной)**  
Многоязычный (EN/AR) RAG-чатбот для страховой компании: LangChain pipeline, OpenAI embeddings, FAISS retrieval, Tesseract OCR. Proof of concept; production deployment не заявляется.  
Стек: Python, Flask, LangChain, OpenAI, FAISS, Tesseract, React.

**English version**  
**Insurance Customer-Support RAG Chatbot (PoC)**  
Role: AI/ML Engineer | Mar 2025  
Multilingual (EN/AR) RAG assistant: LangChain pipeline, OpenAI embeddings, FAISS retrieval, Tesseract OCR. Proof of concept; no production deployment claimed.  
Stack: Python, Flask, LangChain, OpenAI, FAISS, Tesseract, React.

---

## 2.3 Logistics RAG Bot (PoC)

**Формат:** Компактный проект | **Приоритет для CV:** Средний

### Project Overview

Чат-бот для сотрудников логистической компании по внутренним политикам и нормативным документам (FAQ, политики доставки, опасные грузы). Документы синхронизируются из Google Drive; индекс пересобирается по запросу.

### Context and Scope

- **Тип:** SoftTeco, PoC для тендера (RFX)
- **Период:** 19 марта — 1 апреля 2025
- **Git:** отсутствует
- **Роль:** AI/ML Engineer
- **Статус:** PoC; production deployment **не подтверждён** (TC-3: Flask `debug=True`; архив `dev@18.207.3.101` побайтно идентичен `STALogistic.zip` — деплой на AWS не подтверждён)

### Architecture

Flask API (`/chat`, `/update-vectors`), `text_loader.py` (Google Drive API, service account), `vectorizer.py` (DOCX/PDF/TXT → чанки → OpenAI embeddings → FAISS). Frontend React 19 + Vite + Tailwind.

### Technology Stack

Python, Flask, LangChain, OpenAI GPT-4 + embeddings, FAISS, Google Drive API, pypdf/docx2txt, React, Vite, Tailwind.

### CV Description

**Русский вариант (основной)**  
RAG-ассистент по внутренним регламентам логистической компании с синхронизацией из Google Drive и пересборкой индекса по запросу. Proof of concept.  
Стек: Python, Flask, LangChain, OpenAI GPT-4, FAISS, Google Drive API, React, Tailwind.

**English version**  
**Logistics Knowledge-Base RAG Chatbot (PoC)**  
Role: AI/ML Engineer | Mar–Apr 2025  
RAG assistant over internal logistics policies with Google Drive sync and on-demand re-indexing. Proof of concept.  
Stack: Python, Flask, LangChain, OpenAI GPT-4, FAISS, Google Drive API, React, Tailwind.

---

## 2.4 Image QC Toolkit

**Формат:** Полноценный проект | **Приоритет для CV:** Средний

### Project Overview

Набор инструментов для автоматической проверки больших датасетов изображений: фильтры по содержимому (ногти, фото с маркером), детекция размытых кадров, поиск выбросов и аномалий, кластеризация, утилиты загрузки и очистки.

### Context and Scope

- **Тип:** SoftTeco (`_softeco/1_deepx`)
- **Период:** июнь 2022 — июнь 2023
- **Статус:** использовался в рабочем процессе; обученные веса сохранены

### Architecture

- **Фильтры-классификаторы:** transfer learning ResNet152 (`abkmnhs`, `nail`), VGG16 (`pen-marker`); замороженный backbone, Dense 1024-1024-512, 2 класса; обучение локально + Colab
- **Выбросы:** `ImageSimilarity` (разница, aHash, гистограммы, sentence-transformers embeddings), `alibi-detect OutlierAE` (автоэнкодер), IsolationForest
- **Размытие:** адаптация Multiscale Blurry-Image-Detector (сторонний репозиторий + правки), датасет RealBlur
- **Данные:** выгрузка из БД и Azure Blob Storage; ресайз albumentations

**Ограничение TC-2:** `blur/` и `otd/` — адаптированный сторонний код; собственная реализация в этих модулях не документирована. Корректная формулировка: «adapted an open-source blur detector and trained Keras blur classifiers on project data».

### Technology Stack

Python, TensorFlow/Keras, PyTorch, scikit-learn, alibi-detect, sentence-transformers, OpenCV, Pillow, albumentations, SQLAlchemy, Azure Blob Storage, Google Colab.

### CV Description

**Русский вариант (основной)**  
CV-инструментарий для контроля качества датасетов изображений: обучены фильтры-классификаторы ResNet152/VGG16, построено обнаружение выбросов (автоэнкодеры, perceptual hash, Isolation Forest), адаптирована детекция размытых кадров, реализован экспорт из Azure Blob Storage.  
Стек: Python, TensorFlow/Keras, PyTorch, scikit-learn, alibi-detect, OpenCV, Azure Blob Storage.

**English version**  
**Image Dataset Quality-Control Toolkit**  
Role: AI/ML Engineer | mid-2022 – mid-2023  
CV toolkit: trained ResNet152/VGG16 content filters, built outlier detection (autoencoders, perceptual-hash similarity, Isolation Forest), adapted blur detection, implemented Azure Blob data export.  
Stack: Python, TensorFlow/Keras, PyTorch, scikit-learn, alibi-detect, OpenCV, Azure Blob Storage.

---

## 2.5 HR Bot on spaCy

**Формат:** Полноценный проект | **Приоритет для CV:** Низкий (возраст)

### Project Overview

Корпоративный чат-бот для Google Chat: отвечает сотрудникам на типовые HR-вопросы. Нестандартный подход: вместо классификатора интентов обучена кастомная NER-модель spaCy, где «сущности» — темы вопросов.

### Context and Scope

- **Тип:** SoftTeco, внутренний проект
- **Период:** декабрь 2021 — февраль 2022
- **Роль:** AI/ML Engineer

### Architecture

`train.py` (fine-tuning `ru_core_news_sm` 3.2 на размеченных вопросах → `model/`), `ml_hr.py` (inference), `hr_doc.py` (словарь ответов), `api.py` (Flask-webhook Google Chat, асинхронные ответы через Google API).

### Technology Stack

Python, spaCy (custom NER training), Flask, Google Chat API.

### CV Description

**Русский вариант (основной)**  
Корпоративный HR-чатбот для Google Chat: обучена кастомная NER-модель spaCy (русский язык) для определения тематик вопросов; интеграция через Flask webhook.  
Стек: Python, spaCy, Flask, Google Chat API.

**English version**  
**Internal HR Q&A Bot**  
Role: AI/ML Engineer | Dec 2021 – Feb 2022  
Trained a custom spaCy NER pipeline (Russian) to detect HR intents; integrated with Google Chat via Flask webhook.  
Stack: Python, spaCy, Flask, Google Chat API.

---

## 2.6 Tax-Law Corpus Prep

**Формат:** Инженерная задача / утилита | **Приоритет для CV:** Низкий

### Project Overview

Парсинг ирландских налоговых источников для будущего RAG-ассистента: решения Tax Appeals Commission, VAT Consolidation Act 2010, справочные страницы Revenue по НДС. Проект завершился на этапе подготовки данных (нет модели или сервиса).

### Context and Scope

- **Тип:** SoftTeco (`_softeco/Tax_Copilot`)
- **Период:** октябрь — декабрь 2024
- **Роль:** AI/ML Engineer

### Technology Stack

Python, requests, BeautifulSoup, Selenium, pandas, openpyxl.

### CV Description

**Русский вариант (основной)**  
Скрапинг ирландских налоговых источников для RAG-ассистента: решения Tax Appeals Commission, VAT Consolidation Act 2010, справочные страницы Revenue по НДС. Парсинг VAT Act в иерархический JSON (Part/Chapter/Section).  
Стек: Python, BeautifulSoup, Selenium, pandas.

**English version**  
**Tax-Law Corpus Preparation for an RAG Assistant (Ireland)**  
Role: AI/ML Engineer | Oct–Dec 2024  
Scrapers for Irish tax sources (tribunal determinations, VAT Act, Revenue guidance); parsed VAT Act into Part/Chapter/Section JSON hierarchy.  
Stack: Python, BeautifulSoup, Selenium, pandas.

---

## 2.7 Partner Directory Scraper

**Формат:** Инженерная задача / утилита | **Приоритет для CV:** Низкий

### Project Overview

Небольшая задача по сбору данных: датасет ~1 090 агентств-партнёров e-commerce-платформы из публичного каталога (14 полей: название, сайт, страна, рейтинг, отзывы, бейджи и др.).

### Context and Scope

- **Тип:** SoftTeco (`_softeco/web_scrub`)
- **Период:** июнь 2023
- **Роль:** AI/ML Engineer

### Technology Stack

Python, requests, BeautifulSoup, pandas, ScraperAPI.

### CV Description

**Русский вариант (основной)**  
Пагинированный скрапер каталога партнёров e-commerce-платформы (~1 090 записей, 14 полей).  
Стек: Python, requests, BeautifulSoup, pandas, ScraperAPI.

**English version**  
**Partner Directory Data Collection**  
Role: AI/ML Engineer | Jun 2023  
Paginated scraper with JS rendering (~1,090 records, 14 fields).  
Stack: Python, requests, BeautifulSoup, pandas, ScraperAPI.

---

# Группа 3: Personal AI Products

---

## 3.1 MYKOLA AI

### Project Overview

PoC локального голосового ассистента с акцентом на privacy: обработка звука и логика на устройстве пользователя без внешних API. Реализованы Phase 0/1 (аудио, активация, UI, калибровка); STT/TTS/LLM — в планах, не подключены.

### Context and Scope

- **Тип:** личный / R&D PoC
- **Период:** сентябрь 2026 (git)
- **Статус:** Phase 0/1 работает; LLM/STT/TTS не реализованы

### Architecture

- **Audio:** единый canonical stream через `sounddevice`/PortAudio, ресемплинг, нормализация, VAD (WebRTC), детектор хлопков, wake word (openWakeWord, ONNX)
- **Activation:** машина состояний LOCAL / LOCAL_WEB / EXTERNAL; тройной хлопок исключён архитектурно
- **Calibration:** акустический бенчмарк оборудования и помещения, профиль и рекомендации
- **UI:** PySide6/Qt, три слоя — чат, мастер настройки, диагностика; карточки accept/reject для изменений конфига
- **Config:** YAML, CLI `run.sh`, 20 test-файлов

### Technology Stack

Python 3.11, PySide6/Qt, sounddevice/PortAudio, NumPy/SciPy, WebRTC VAD, openWakeWord + ONNX Runtime, pytest.

### CV Description

**Русский вариант (основной)**  
Privacy-first голосовой ассистент (PoC): единый потоковый аудио-пайплайн (VAD, детектор хлопков, wake word), машина состояний активации, акустическая калибровка, десктоп UI на PySide6.  
Стек: Python, PySide6/Qt, sounddevice, WebRTC VAD, openWakeWord, ONNX Runtime.

**English version**  
**Local-First Voice Assistant (MYKOLA AI)**  
Role: Author | Sep 2026  
Privacy-first voice assistant PoC: single-stream audio pipeline (VAD, clap detection, wake word), activation state machine, acoustic calibration, PySide6 desktop UI.  
Stack: Python, PySide6/Qt, sounddevice, WebRTC VAD, openWakeWord, ONNX Runtime.

---

## 3.2 AI Creative Evaluator

### Project Overview

REST-сервис оценки качества юмора/креатива по 0–100 шкале: LLM-as-a-Judge по 9 взвешенным критериям, OCR для изображений, анализ соответствия аудитории, батч-ранжирование. Отдельно — Telegram AdBot.

### Context and Scope

- **Тип:** личный / продуктовый MVP
- **Период:** ~май 2026 (даты файлов; git отсутствует)
- **Роль:** Author / AI Engineer
- **Статус:** рабочий API; `jobplace.com.ua` указан в README — доступность требует подтверждения

### Architecture

FastAPI: `/evaluate`, `/evaluate/batch`, история, контекстные профили, health. `judge` вызывает OpenAI со structured output (Pydantic); score считается детерминированно в Python из 9 весов (LLM не выполняет арифметику). Playwright → скриншот, Tesseract → OCR, vision-модель для изображений. SQLAlchemy + Alembic + PostgreSQL. Telethon-AdBot. Docker Compose.

### AI/ML Technical Details [CODE VERIFIED]

**9 критериев scoring [CODE VERIFIED: `scoring.py`, `evaluator.py`]**

Финальный score = взвешенная сумма 9 LLM-subscores (0–100 каждый), считается в `compute_humor_quality_score()`:

```python
raw = (
    weight_setup_quality        * setup_quality
  + weight_punchline_strength   * punchline_strength
  + weight_incongruity          * incongruity
  + weight_surprise             * surprise
  + weight_clarity              * clarity
  + weight_timing               * timing
  + weight_originality          * originality
  + weight_style_consistency    * style_consistency
  + weight_overexplanation_risk * (100 - overexplanation_risk)   # инвертирован
)
return round(raw)
```

Критерии: `setup_quality`, `punchline_strength`, `incongruity`, `surprise`, `clarity`, `timing`, `originality`, `style_consistency`, `overexplanation_risk` (инвертирован — высокий риск = штраф).

**Evaluation pipeline [CODE VERIFIED: `evaluator.py`]**

```
run_evaluation(req, context):
  1. _build_context_section()     ← cultural_references, tone_baseline
  2. prepare_image_parts()        ← image_url / image_base64
  3. extract_text_from_image()    ← Playwright screenshot → Tesseract OCR
  4. evaluate_quality()           ← parallel (если include_audience_fit):
     analyze_audience_fit()       ←   asyncio.gather()
  5. compute_humor_quality_score() ← детерминированный Python, не LLM
  6. generate_improved_variants() ← rewriter с recommendation
  → return: score, subscores, humor_types, summary, recommendation, variants, audience_fit
```

**Multimodal content [CODE VERIFIED: `evaluator.py:60-67`]**
- Прямые image URLs: `_is_direct_image_url()` — без скриншота
- URL страниц: Playwright → PNG-скриншот → `extract_text_from_image()` через vision модель
- Extracted text добавляется в content description как `[text extracted from image]`
- При ошибке скриншота + нет base64: `image_parts = None`, evaluate text only

**Принцип «LLM никогда не выполняет арифметику»:** OpenAI возвращает 9 int-значений через structured output (Pydantic schema), Python суммирует с весами — нет риска ошибки LLM в математике.

### Technology Stack

Python 3.12, FastAPI, OpenAI API (structured output + vision), Pydantic, SQLAlchemy, Alembic, PostgreSQL, Playwright, Tesseract (pytesseract), Telethon, Docker.

### CV Description

**Русский вариант (основной)**  
LLM-as-a-Judge сервис оценки качества: 9-критериальный scoring, детерминированное агрегирование, скриншоты страниц, OCR, Telegram AdBot.  
Стек: Python, FastAPI, OpenAI, Pydantic, SQLAlchemy, PostgreSQL, Playwright, Tesseract.

**English version**  
**LLM-Based Creative Quality Evaluation Service**  
Role: Author / AI Engineer | 2026  
LLM-as-a-Judge service: 9-criterion scoring, deterministic aggregation, page screenshots, OCR, Telegram AdBot.  
Stack: Python, FastAPI, OpenAI, Pydantic, SQLAlchemy, PostgreSQL, Playwright, Tesseract.

---

## 3.3 JobPlace Analytic

### Project Overview

Платформа аналитики рынка труда Украины: агрегирует вакансии и резюме из Telegram, work.ua, djinni и других источников, нормализует, геокодирует, строит аналитику и карту. Поверх данных — AI Chat и Advisor (LangGraph), слой forecasting с Bayesian корреляциями.

### Context and Scope

- **Тип:** коммерческий / продукт
- **Период:** апрель 2026 — октябрь 2026 (git: 216 коммитов `Nik` + 2)
- **Статус:** рабочий продукт с публичным доменом `jobplace.com.ua` (по документации)

### Architecture

- **Backend:** Django + DRF, PostgreSQL, Qdrant, fastembed; доменные приложения (vacancies, candidates, employers, dashboard, advisor, ai_flow, correlation, forecasting)
- **Data ingestion:** Telethon (Telegram-каналы), HTML/API-скраперы (work.ua, djinni.co, Lobby X/WP REST API), нормализация, дедупликация, геокодинг, EDR/DOU-проверка работодателей, fuzzy matching
- **Data sources [CODE VERIFIED]:** вакансии — Telegram-каналы (Telethon, 31 канал из `vacancy_channels.json`), work.ua (`scrape_workua.py`), Lobby X (`scrape_thelobbyx.py`), djinni.co /jobs (`scrape_djinni_jobs.py`); резюме — work.ua каталог (`candidates/sources/workua.py`, `active: true`), djinni.co IT-специалисты (`candidates/sources/djinni.py`, `active: true`), Telegram resume-каналы (`candidates/sources/telegram.py`, `active: true` в `config/candidate_sources.yaml`)
- **AI:** LangGraph workflows с типизированным state и checkpointing; LLM-провайдер — OpenAI-compatible (production: Cloudflare AI Gateway; fallback: Ollama); RAG-advisor через Qdrant; LLM не генерирует SQL
- **Forecasting:** Bayesian Beta-prior, корреляции событий и рынка с временным лагом (mobilization → male roles demand; men ≤22 leave law → supply outflow); **auto-import events из daily clusters news-системы**
- **Privacy:** агрегатор — не публикует персональные данные; контакты из текста удаляются; link-back к оригинальному объявлению
- **Security:** узкие read-only tools, server-side validation, rate limiting, allow-list категорий
- **Infra:** Docker Compose (app, scheduler, postgres, qdrant, cloudflared, scam-classifier), Traefik/VPS, GitLab CI

### Technology Stack

Python, Django/DRF, PostgreSQL, Qdrant + fastembed, LangGraph, OpenAI-compatible LLM (Cloudflare AI Gateway в production), Telethon, Pandas/PyArrow/SciPy, BeautifulSoup/lxml, rapidfuzz, Chart.js, Leaflet, Cloudflare Tunnel, Traefik, Docker, GitLab CI.

### CV Description

**Русский вариант (основной)**  
Многоисточниковая аналитическая платформа рынка труда: сбор данных (Telegram + job boards), LangGraph AI Chat/Advisor, Bayesian прогнозирование на основе новостных событий, геопространственная аналитика.  
Стек: Python, Django/DRF, PostgreSQL, Qdrant, LangGraph, Cloudflare AI Gateway, Docker.

**English version**  
**AI Labor-Market Analytics Platform**  
Role: Lead / Full-Stack AI Engineer | Apr 2026 – Oct 2026  
Multi-source labor-market platform: ingestion (Telegram + job boards), LangGraph AI Chat/Advisor, Bayesian news-event forecasting, geospatial analytics.  
Stack: Python, Django/DRF, PostgreSQL, Qdrant, LangGraph, Cloudflare AI Gateway, Docker.

---

## 3.4 JobPlace Workspace Platform

### Project Overview

Greenfield multi-tenant платформа рабочих пространств: каждый клиент получает изолированную tenant-БД с документами, задачами, таблицами, messenger и AI-агентами с policy-ограничениями.

### Context and Scope

- **Тип:** коммерческий / greenfield-продукт
- **Период:** июнь 2026 — сентябрь 2026 (git: 61 коммит `Nik` + 1)
- **Статус:** реализован; production-тенанты не подтверждены

### Architecture

- **Backend:** FastAPI, сервисы platform / tenant / ingestion / agent_runtime / validator_policy / messenger; PostgreSQL `platform_db` + отдельная БД на tenant; Alembic
- **Frontend:** Next.js (App Router), TypeScript, Tailwind, shadcn/ui
- **AI:** OpenAI-compatible LLM (mock → Ollama → внешние API), Qdrant, parser agent
- **Documents:** trafilatura, Selenium, pypdf, python-docx, openpyxl; импорт XLSX/CSV
- **Auth/Security:** JWT, Google OAuth, bcrypt, Fernet-шифрование секретов тенантов, policy-слой, rate limiting, injection tests
- **Realtime:** WebSocket messenger
- **DB isolation [CODE VERIFIED]:** `platform_db` (платформа) + per-tenant PostgreSQL в том же контейнере; `provision_tenant()` создаёт отдельную БД+роль (`tenant_db_{hash}`); `_engine_for(registry)` строит per-request engine к tenant DB через least-privilege роль; `table_editor.py` всегда подключается через эту роль; контейнеры `jpp-*` с уникальными портами — не конфликтуют с другими стеками
- **Backup [CODE VERIFIED]:** `ops/db-backup/backup.sh` — pg_dump каждые 6 ч (`BACKUP_INTERVAL_HOURS`), хранятся **2 последних** дампа на базу (`BACKUP_KEEP`); дампит `platform_db` + все БД с префиксом `tenant_db_*`
- **Environment guard [CODE VERIFIED]:** Pydantic `model_validator` `_refuse_placeholder_secrets` в `app/core/config.py`; при `ENVIRONMENT=staging|production` отказывает стартовать если JWT_SECRET, SECRETS_ENCRYPTION_KEY, DB_ADMIN_PASSWORD или PLATFORM_DB_PASSWORD остаются `change-me-*`
- **Infra:** Docker Compose, Cloudflare Tunnel, 40 test-файлов

### Technology Stack

Python, FastAPI, PostgreSQL, Qdrant, Next.js, TypeScript, Tailwind, JWT, Google OAuth, WebSocket, cryptography/Fernet, bcrypt, Docker.

### CV Description

**Русский вариант (основной)**  
Multi-tenant AI-платформа рабочих пространств: PostgreSQL на платформу + изолированная БД на тенант, ingestion документов, Qdrant контекстный индекс, AI agent runtime с policy enforcement.  
Стек: Python, FastAPI, PostgreSQL, Qdrant, Next.js, TypeScript, JWT, WebSocket, Docker.

**English version**  
**Multi-Tenant AI Workspace Platform**  
Role: Lead Backend / AI Platform Engineer | Jun 2026 – Sep 2026  
Platform DB + per-workspace PostgreSQL isolation, document ingestion, Qdrant context index, AI agent runtime with policy enforcement.  
Stack: Python, FastAPI, PostgreSQL, Qdrant, Next.js, TypeScript, JWT, WebSocket, Docker.

---

## 3.5 RadarTerra

### Project Overview

Учебный, но работающий стенд: четыре основных агента (Query → Parser → Analyzer → Reporter) общаются по протоколу A2A, инструменты вызывают через MCP. Поиск, мониторинг и анализ рынка недвижимости.

### Context and Scope

- **Тип:** Educational / Research stand
- **Период:** октябрь 2026 (git)
- **Статус:** работающий стенд с 6 агентами, MCP-инструментами и Web UI; PostgreSQL/Qdrant/Cloudflare — ещё не реализованы (текущее хранилище: SQLite)

### Architecture

**Agents [CODE VERIFIED: `agents/`]:** `query_agent`, `parser_agent`, `analyzer_agent`, `reporter_agent`, `listing_verification_agent`, `market_intelligence_agent`; A2A JSON-RPC, Agent Card discovery, `context_id`.  
**MCP servers [CODE VERIFIED: `mcp_servers/`]:** `realestate_mcp.py`, `comparables_mcp.py`, `telegram_mcp.py`; инструменты возвращают JSON.  
**Workflow:** query_agent → parser_agent → analyzer_agent → reporter_agent (chain без центрального оркестратора; каждый агент знает только соседа).  
**LLM:** Ollama (`qwen3:0.6b`), fallback-режим.  
**Backend:** FastAPI, auth, chat, monitoring, admin; SQLite.  
**Observability:** OpenTelemetry API/SDK/OTLP → Jaeger; телеметрия A2A/MCP вызовов.  
**Tests:** 82 test-файла.

### Technology Stack

Python, A2A SDK, MCP SDK, FastAPI, Ollama (Qwen3), SQLite, OpenTelemetry, Docker.

### CV Description

**Русский вариант (основной)**  
Цепочка A2A-агентов для анализа рынка недвижимости (query/parse/analyze/report) без центрального оркестратора, MCP tool servers, локальный LLM, OpenTelemetry трейсинг.  
Стек: Python, A2A SDK, MCP SDK, FastAPI, Ollama, OpenTelemetry, Docker.

**English version**  
**Multi-Agent Real-Estate Intelligence Platform (RadarTerra)**  
Role: Author / AI Agent Engineer | Oct 2026  
A2A agent chain (query/parse/analyze/report) without central orchestrator, MCP tool servers, local LLM, OpenTelemetry tracing.  
Stack: Python, A2A SDK, MCP SDK, FastAPI, Ollama, OpenTelemetry, Docker.

---

## 3.6 DevLink / Remote Access Control Center

> **Portfolio decision:** Одна portfolio entry — два отдельных технических воплощения одной идеи (удалённый доступ к локальной машине для AI coding agents). Общего кода нет.

---

### DevLink (Node.js / Express)

**Context:** личный / внутренний инструмент | Октябрь 2026 | Роль: Author / AI Engineer

Локальный Node.js-шлюз: запускает сессии Claude Code / Codex против выбранного проекта и стримит ход работы в мобильный браузер. Turn отделён от SSE-соединения; replay при reconnect; approvals для destructive tool calls; публикация через Cloudflare Tunnel; PIN-логин.

**Tech:** Node.js, Express 5, SSE, React 19 + TypeScript, `@anthropic-ai/claude-agent-sdk`, Codex app-server (JSON-RPC over stdio), Cloudflare Tunnel.

---

### Remote Access Control Center (Python / FastAPI)

**Context:** личный / внутренний инструмент | Август 2026 | Роль: Author / AI Engineer

FastAPI-сервис: централизованный реестр проектов, git-состояние, живые Claude Code сессии, monitoring, approvals. Cloudflare Access JWT auth; systemd user unit; mobile-first PWA.

**Tech:** Python, FastAPI, SQLite, PyJWT, Claude Agent SDK, tmux/pty, Git CLI, Cloudflare Tunnel/Access, systemd.

---

### CV Description (единая entry)

**Русский вариант (основной)**  
Два воплощения одной идеи удалённого AI dev gateway: (1) Node.js/Express/SSE шлюз с replay ходов и двумя AI-адаптерами; (2) Python/FastAPI панель управления с реестром проектов, мониторингом live-сессий, Cloudflare Access auth.  
Стек: Node.js, Express, React, Claude Agent SDK | Python, FastAPI, SQLite, Cloudflare Access.

**English version**  
**Remote AI Dev Gateway (DevLink / Remote Access Control Center)**  
Role: Author / AI Engineer | Aug 2026 – Oct 2026  
Two implementations of the same concept: (1) Node.js/Express/SSE gateway with turn-replay and two AI provider adapters; (2) Python/FastAPI control plane with project registry, live session monitoring, and Cloudflare Access auth.  
Stack: Node.js, Express, React, Claude Agent SDK | Python, FastAPI, SQLite, Cloudflare Access.

---

## 3.7 ErikFreight

### Project Overview

POC AI-ассистента операций для американской грузовой логистики. Два модуля: AI Sales Assistant (обработка звонков/транскриптов, извлечение данных, preview записи в CRM) и Fleet (read/acknowledge API). Demo-режим с deterministic LLM provider, dry-run и execution traces.

### Context and Scope

- **Тип:** контрактный / POC
- **Период:** октябрь 2026 (файлы; git без коммитов)
- **Роль:** Author / AI Engineer

### Architecture

FastAPI, PostgreSQL, SQLAlchemy async, Alembic; модули sales/fleet/traces/dashboard. LLM gateway с demo-провайдером; строгая Pydantic-валидация. API-клиенты с retry/pagination/token refresh. HubSpot CRM write preview. `DRY_RUN=true` по умолчанию. React 18 + TypeScript + Vite. Docker Compose.

```
src/erikfreight/
  api_clients/      vendor clients (retry, pagination, token refresh)
  llm/              single LLM Gateway + demo provider
  modules/sales/    vertical slice (service, schemas, router)
  modules/fleet/    read/acknowledge API only
  modules/traces/   execution trace API
  services/         audit, safety, tracing, integrations
  demo/             idempotent demo seed
frontend/           React + TypeScript + Vite
alembic/            migrations
```

**Demo flow [DOC ONLY: README]:**
- Sales call `demo-call-1001` → Process → структурированная LLM-экстракция → HubSpot CRM preview
- Execution Traces: каждый span (load → LLM → validate → persist → preview → audit)
- Idempotent replay: повторный Process → нет дублирования preview
- `demo-call-1003` без транскрипта: failure path (HTTP 422 + `error` trace)

**Safety defaults [DOC ONLY: README]:**
```
DRY_RUN=true
ALLOW_CRM_WRITES=false
ALLOW_RECORDING_DOWNLOAD=false
ALLOW_EXTERNAL_NOTIFICATIONS=false
```

**LLM Gateway:** без `LLM_API_KEY` → deterministic demo extractor с той же Pydantic-схемой; с ключом → real provider. Позволяет работать и демонстрировать без реального LLM.

### Technology Stack

Python 3.12, FastAPI, PostgreSQL, SQLAlchemy async, Alembic, Pydantic, React 18, TypeScript, Vite, Docker Compose.

### CV Description

**Русский вариант (основной)**  
AI-ассистент операций для грузовой логистики: обработка звонков через LLM и CRM preview, fleet exception API; demo-режим с детерминированным провайдером, dry-run и трейсингом.  
Стек: Python, FastAPI, PostgreSQL, SQLAlchemy, Pydantic, React, Docker.

**English version**  
**AI Operations Assistant for Trucking (ErikFreight)**  
Role: Author / AI Engineer | Oct 2026  
Sales-call processing with LLM extraction and CRM preview, fleet exception API; demo mode with deterministic provider, dry-run, and execution tracing.  
Stack: Python, FastAPI, PostgreSQL, SQLAlchemy, Pydantic, React, Docker.

---

## 3.8 Crypto-Chat Prototype

**Формат:** Компактный проект | **Приоритет для CV:** Средний

### Project Overview

Прототип веб-приложения с пятью тематическими чатами по блокчейн-аналитике. Основная функциональность: LLM-to-GraphQL генерация запросов. Работа с реальными блокчейн-данными велась на удалённом сервере во время разработки (подтверждено пользователем; конкретные endpoint'ы не сохранились в репозитории).

### Context and Scope

- **Тип:** личный
- **Период:** август 2023 (ранние файлы), основной код март–апрель 2025
- **Статус:** прототип; production-использование не заявляется

### Architecture

FastAPI: 5 пар эндпоинтов (создаются в цикле), история в `chats.csv`. Маршрутизация по ключевым словам: запрос → `GraphQLQueryGenerator` (LangChain PromptTemplate | OpenAI, схема и примеры в промпте, `GraphQLAPIWrapper`). React 19 + Vite + Tailwind (shadcn/Radix). Отдельные исследования: `cripto_ccxt` (ccxt, Kraken), `cripto_the_graph` (пулы и свопы Camelot в SQLite).

**По коду (TC-4):** адрес в репозитории — публичный тестовый сервис (Star Wars API); 38 записей в логе без GraphQL-ответов. Векторная заготовка (`/update-vectors`) не подключена к answering.

### Technology Stack

Python, FastAPI, LangChain, OpenAI API, GraphQL, React, Vite, Tailwind, pandas, SQLite, ccxt.

### CV Description

**Русский вариант (основной)**  
Прототип LLM text-to-GraphQL для блокчейн-аналитики; во время разработки работал на удалённом сервере с реальными блокчейн-данными. FastAPI backend с 5 чатами, React multi-chat UI, отдельные исследовательские скрипты по биржам и DEX.  
Стек: Python, FastAPI, LangChain, OpenAI, GraphQL, React, Vite, ccxt.

**English version**  
**Blockchain Analytics Chat (Prototype)**  
Role: Author | Mar–Apr 2025 (earlier prototype Aug 2023)  
LLM text-to-GraphQL generation prototype; deployed on a remote server with live blockchain data during development. Five-chat FastAPI backend, React multi-chat UI, separate exchange/DEX research scripts.  
Stack: Python, FastAPI, LangChain, OpenAI, GraphQL, React, Vite, ccxt.

---

# Группа 4: Government / Public Sector — Cyber Police

> Государственный контур Украины (правоохранительный). Источник: `PROJECT_PORTFOLIO_REPORT.md` (Dell).

---

## 4.1 Telegram Corpus Analysis

**Формат:** Компактный проект | **Приоритет для CV:** Средний

### Project Overview

Исследование методов поиска связанных сообщений в большом корпусе Telegram (дамп PostgreSQL ~9.7 ГБ, таблица `messages`) на русском и украинском. Два подхода: семантическая близость + пересечение именованных сущностей.

### Context and Scope

- **Тип:** государственный контур
- **Период:** январь — апрель 2023
- **Роль:** AI/ML Engineer
- **Статус:** исследовательский прототип; без оформленного сервиса и метрик

### Architecture

Предобработка (лемматизация, стоп-слова) + векторное сходство spaCy `ru_core_news_lg`; NER на MITIE (ru/uk) и spaCy; выборка из PostgreSQL (`psycopg2`, pandas); word2vec/GloVe-модели.

### Technology Stack

Python, spaCy, MITIE, PostgreSQL, pandas, word2vec/GloVe.

### CV Description

**Русский вариант (основной)**  
Прототип инструментария поиска по большому корпусу Telegram (PostgreSQL) на русском и украинском: векторная близость + пересечение именованных сущностей.  
Стек: Python, spaCy, MITIE, PostgreSQL, pandas, word embeddings.

**English version**  
**Telegram Corpus Text-Similarity and NER Analysis (RU/UK)**  
Role: AI/ML Engineer | Jan–Apr 2023  
Prototype toolkit: vector similarity + entity-overlap search over a large Telegram PostgreSQL dump in Russian and Ukrainian.  
Stack: Python, spaCy, MITIE, PostgreSQL, pandas, word embeddings.

---

## 4.2 Prozorro Scraper

**Формат:** Компактный проект | **Приоритет для CV:** Средний

### Project Overview

Двухэтапный Selenium-скрапер данных госзакупок ПО для информационной безопасности (Prozorro, коды ДК 021:2015) для анализа на признаки коррупции. Реализован только сбор и подготовка данных: аналитики и моделей нет.

### Context and Scope

- **Тип:** государственный контур
- **Период:** июнь — октябрь 2023 (1 git-коммит 28 июня, твой)
- **Роль:** AI/ML и скрапинг — твои

### Architecture

Selenium Firefox: перебор кодов из `codes.csv` → ссылки → разбор страницы договора → CSV. Таблицы договоров 2022–2024 (заказчик, поставщик, суммы, даты, статус).

### Technology Stack

Python, Selenium, BeautifulSoup, requests, pandas.

### CV Description

**Русский вариант (основной)**  
Двухэтапный Selenium-пайплайн сбора данных о госзакупках ПО для информационной безопасности (Prozorro, Украина) в структурированные датасеты.  
Стек: Python, Selenium, BeautifulSoup, requests, pandas.

**English version**  
**Public Procurement Data Scraper (Ukraine)**  
Role: Author | Jun–Oct 2023  
Two-stage Selenium pipeline collecting Ukrainian public procurement contracts for security software into structured datasets.  
Stack: Python, Selenium, BeautifulSoup, requests, pandas.

---

## 4.3 CSV → Elasticsearch

**Формат:** Инженерная задача | **Приоритет для CV:** Низкий

Тестовое задание: загрузка таблицы клиентов (21 запись) из CSV в Elasticsearch через bulk API. Фронтенд (Vue) — стандартный шаблон без таблицы. Январь 2023.

**Tech:** Python, pandas, Elasticsearch (bulk), Vue + webpack.

**CV (рус):** «Реализовал пайплайн CSV → JSON → индексация в Elasticsearch через bulk API (тестовое задание).»

**CV (eng):** «Implemented a CSV → JSON → Elasticsearch bulk-indexing pipeline (test assignment).»

---

## 4.4 Drone Research

**Формат:** Полноценный проект | **Приоритет для CV:** Низкий (описание кратко, одна строка в Research)

### Project Overview

Исследовательские эксперименты вокруг анализа аэрофотосъёмки. Две независимые технические линии:
1. Сшивка спутниковой карты по GPS-координатам через Google Static Maps API
2. Поиск near-duplicate изображений: эмбеддинги предобученной модели BiT + LSH (random-projection hash tables)

### Context and Scope

- **Тип:** государственный контур
- **Период:** февраль 2023 (4 видео DJI ~12 ГБ, фото с дрона, файл координат)
- **Статус:** исследовательские ноутбуки; на реальных кадрах с дрона BiT не применялся; детекции объектов нет

**Важно:** `flower_model_bit_0.96875` — загруженная предобученная модель из туториала Keras, не обученная тобой.

### Technology Stack

Python, TensorFlow/Keras (BiT embeddings), LSH, tensorflow-datasets, Pillow, Google Maps Static API.

### CV Description

**Русский вариант (основной)**  
«Реализовал экспериментальные workflows аэрофотосъёмки: сшивка спутниковых тайлов по GPS-координатам и поиск near-duplicate изображений с помощью BiT embeddings + LSH (Python, TensorFlow).»

**English version**  
«Prototyped aerial-imagery workflows: satellite-tile stitching by GPS coordinates and near-duplicate image retrieval using pretrained BiT embeddings with LSH (Python, TensorFlow).»

---

# Группа 5: Militar

> Военные AI/ML-проекты. Военный контекст указан; реальные тексты перехватов, позывные, координаты, структуры, личный состав не раскрываются.

---

## 5.1 SPEKTR News Forecasting

### Project Overview

Модульный аналитический pipeline: сбор новостей из GDELT, MediaCloud и Telegram → нормализация и дедупликация → кластеризация по дням → cross-day links → temporal trends → argument map → LLM-отчёты → forecasting со сценариями и вероятностями.

### Context and Scope

- **Тип:** исследовательский / внутренний (военный домен)
- **Период:** май 2026 — июль 2026 (git: 141 коммит `Nik`)
- **Статус:** реализован end-to-end pipeline; качество прогнозов не подтверждено

### Architecture

**Ingestion:** GDELT, MediaCloud, Telethon; raw → normalized → language detection → topic filter → entity extraction.  
**Processing:** sentence-transformers/torch embeddings, кластеризация, `daily_clusters`, cross-day links, `temporal_trends`, argument nodes/edges.  
**LLM:** Ollama `qwen2.5:14b` (тяжёлые фазы), кластерные summary и отчёты на украинском; keyword-first классификация + LLM-fallback.  
**Storage:** PostgreSQL + pgvector, Qdrant.  
**Dashboard/API:** FastAPI, статический frontend, API для кластеров/трендов/отчётов/карт/сценариев.  
**Scheduling:** APScheduler, daily-скрипты (forecast cards, scenarios, backtests).  
**Infra:** Docker Compose, Alembic, Cloudflare Tunnel.

### Technology Stack

Python 3.12, PostgreSQL + pgvector, Qdrant, Sentence-Transformers/Torch, Ollama (Qwen2.5), FastAPI, APScheduler, GDELT, MediaCloud, Telethon, spaCy, Transformers, langdetect, Docker.

### CV Description

**Русский вариант (основной)**  
End-to-end пайплайн анализа новостей: сбор (GDELT, MediaCloud, Telegram) → кластеризация на основе эмбеддингов → временны́е тренды → LLM-аналитические отчёты → вероятностное прогнозирование сценариев.  
Стек: Python, PostgreSQL/pgvector, Qdrant, Sentence-Transformers, Ollama, FastAPI, Docker.

**English version**  
**News Event Forecasting Pipeline (SPEKTR)**  
Role: Author / ML & Data Engineer | May 2026 – Jul 2026  
End-to-end pipeline: news ingestion (GDELT, MediaCloud, Telegram) → embedding-based clustering → temporal trends → LLM analytical reports → probabilistic scenario forecasting.  
Stack: Python, PostgreSQL/pgvector, Qdrant, Sentence-Transformers, Ollama, FastAPI, Docker.

---

## 5.2 Radio Embedding Factory

### Project Overview

«Project 1» в связке с `static-moov`: инструмент подготовки датасета и review-workflow для русскоязычной conversational embedding-модели. Читает versioned canonical artifact из static-moov (read-only), строит contextual units, пары и splits. **Milestone 1 завершён; Milestone 2–6 (обучение, benchmark, evaluation) не начаты.**

### Context and Scope

- **Тип:** военный AI/ML, исследовательский
- **Период:** сентябрь 2026 (git: 1 коммит)
- **Статус:** Milestone 1 реализован полностью; обучение и benchmark отсутствуют

### Architecture

- **Input:** read-only чтение canonical contract `output_v2` из static-moov (contract_version 1.0, ds_2587390b422c6eb9)
- **Dataset:** нормализация текста (9 правил, включая `ё → е`), mining пар, лексиконы мата/сленга/типичных ошибок распознавания (входные данные — уже готовые текстовые расшифровки, ASR не разрабатывался)
- **Statistics:** 7 источников в canonical, 57 350 turns + 443 `no_turns_detected` = **57 793 contextual units**, **2 813 candidate pairs**, splits (1 150+1 213+450+914)
- **Splits:** group-aware split + temporal holdout; **leakage pass=true** (подтверждено `leakage_report.json`)
- **Review:** очередь accept/reject/edit → Gold Set; Gold Set = 0 (не использовался), review_log отсутствует
- **API:** FastAPI на `127.0.0.1:8901` с эндпоинтами health/report/samples/leakage/pairs/review/gold
- **Training:** `torch`/`sentence-transformers` объявлены как optional-зависимости, **не используются**; Milestone 2–6 в статусе «не начато»
- **5 590 сцен** использовано в pipeline из **5 739 canonical сцен**

### Technology Stack

Python 3.12, FastAPI, pydantic, openpyxl (доменный словарь). `sentence-transformers`, `torch`, `scikit-learn` — optional-зависимости, не активны.

### CV Description

**Русский вариант (основной)**  
Воспроизводимая dataset factory для embedding-модели: чтение canonical contract, 57 793 contextual units, детерминированное mining пар, group-aware splits с leakage audit (pass=true), очередь human review, FastAPI dataset API. Training pipeline не реализован (Milestone 2–6 не начаты).  
Стек: Python, FastAPI, pydantic.

**English version**  
**Domain Embedding Dataset & Training Factory**  
Role: Author / ML Data Engineer | Sep 2026  
Reproducible dataset factory: canonical contract reader, 57,793 contextual units, deterministic pair mining, group-aware splits with leakage audit (pass=true), human-review queue, FastAPI dataset API. Training pipeline not implemented (Milestone 2–6 not started).  
Stack: Python, FastAPI, pydantic.

---

## 5.3 Delivery EDA / Forecast

### Project Overview

Локальный инструмент прогноза количества доставок на следующие 24 часа по журналам в DOCX-файлах. Streamlit-приложение, работает полностью локально без внешних API.

### Context and Scope

- **Тип:** военный домен / внутренняя аналитика
- **Период:** сентябрь 2026 (даты файлов; git отсутствует)
- **Роль:** Author / AI/ML Engineer

### Architecture

`python-docx` → нормализация → HIST/CURRENT-признаки → scikit-learn модели + joblib; аномалии, новые адресаты, сдвиг категорий; объяснение прогноза; Streamlit UI на `127.0.0.1`.

### Technology Stack

Python 3.12, Streamlit, pandas, NumPy, scikit-learn, python-docx, Matplotlib, PyArrow, joblib.

### CV Description

**Русский вариант (основной)**  
Streamlit-приложение прогноза объёма доставок на следующий день из DOCX-журналов; признаки HIST/CURRENT, обнаружение аномалий, локальные модели scikit-learn.  
Стек: Python, Streamlit, pandas, scikit-learn, python-docx.

**English version**  
**Local Delivery Volume Forecasting Tool**  
Role: Author / AI/ML Engineer | Sep 2026  
Streamlit app forecasting next-day delivery volume from DOCX logs; HIST/CURRENT features, anomaly detection, local scikit-learn models.  
Stack: Python, Streamlit, pandas, scikit-learn, python-docx.

---

## 5.4 static-moov

### Project Overview

Local-first движок анализа исторических транскрибированных радиоперехватов. Pipeline превращает сырые Excel-расшифровки в структурированный датасет: эпизоды, атрибуция говорящих, частотные и коммуникационные группы, событийный движок, «пьесы», Euler-диаграммы и карта перемещений. **Владелец canonical contract `output_v2`, который читает Radio Embedding Factory.**

### Context and Scope

- **Тип:** военный AI/ML
- **Период:** сентябрь 2026 (git: 6 коммитов)
- **Статус:** pipeline stage1–8 реализован; артефакты `output_v2` присутствуют; метрики качества атрибуции не подтверждены
- **Инвариант:** no-cloud (локальный LLM через Ollama), тест на это есть

### Architecture

Stage 1–8: загрузка/дедупликация, очистка и разбиение на реплики, нормализация позывных, атрибуция говорящих (L0–L3), события, сборка сцен. Analytics: Leiden/igraph community detection, networkx, frequency groups, plays, карта. LLM: Ollama `qwen3:8b` для спорных атрибуций (OpenAI-overlay помечен legacy). API/UI: FastAPI `127.0.0.1:8900`, React 19 + Vite + Tailwind + MapLibre.

### Technology Stack

Python 3.12, networkx, igraph + leidenalg, FastAPI, Ollama (qwen3:8b), React + TypeScript, MapLibre GL, openpyxl.

### CV Description

**Русский вариант (основной)**  
8-этапный ETL-пайплайн: Excel → эпизоды, атрибуция говорящих (правила + локальный LLM), обнаружение коммуникационных групп (Leiden), событийный движок, геопространственные нарративы. Инвариант «без облака».  
Стек: Python, networkx, igraph/leidenalg, FastAPI, Ollama, React, MapLibre.

**English version**  
**Radio Communication Text Analytics Pipeline**  
`[INTERNAL ONLY / NOT FOR PUBLIC CV: operational domain details below]`  
Role: Author / Data & Backend Engineer | 2026  
8-stage ETL pipeline: raw text transcripts → episodes, speaker attribution (rules + local LLM), communication group detection (Leiden), event engine, geospatial narratives. No-cloud invariant enforced. Input: pre-existing text transcriptions (no ASR developed).  
Stack: Python, networkx, igraph/leidenalg, FastAPI, Ollama, React, MapLibre.

---

## 5.5 News Analyzer (OSINT)

### Project Overview

CLI-инструмент: сбор новостей с украинских сайтов, отбор значимых материалов через LLM и генерация аналитической сводки для руководства.

### Context and Scope

- **Тип:** военный домен / личный / исследовательский
- **Период:** август 2025 (даты файлов; git отсутствует)
- **Роль:** Author / AI Engineer

### Architecture

`requests` + BeautifulSoup + lxml; нормализация времени и украинских дат; OpenAI API с OSINT-промптом, батчи и задержки; генерация `.txt`-отчётов в `reports/`. Нет БД, веб-интерфейса, оркестратора и тестов.

### Technology Stack

Python 3.12, requests, BeautifulSoup, lxml, OpenAI API.

### CV Description

**Русский вариант (основной)**  
CLI-пайплайн сбора украинских новостей, LLM-фильтрация с OSINT-промптами, генерация текстовых отчётов.  
Стек: Python, requests, BeautifulSoup, OpenAI API.

**English version**  
**Automated OSINT News Briefing Tool**  
Role: Author / AI Engineer | Aug 2025  
CLI pipeline collecting Ukrainian news, LLM-filtering with OSINT prompts, text report generation.  
Stack: Python, requests, BeautifulSoup, OpenAI API.

---

## 5.6 Gurnalu Secure Storage

### Project Overview

Self-hosted хранилище служебной документации с иерархическим RBAC, версионированием, шифрованием и обязательным WebAuthn/passkey-фактором.

### Context and Scope

- **Тип:** военный домен / личный / внутренний
- **Период:** сентябрь 2026 (файлы; git отсутствует)
- **Роль:** Author / AI Engineer

### Architecture

FastAPI, SQLAlchemy, SQLite; сервисы auth/files/WebAuthn/backup/seed. **WebAuthn [CODE VERIFIED]:** ручная реализация assertion verification (CBOR/COSE, ES256/ES384/ES512/RS256/EdDSA), replay protection, CSRF/Origin checks, rate limit, security headers — без высокоуровневых WebAuthn-библиотек; использует `cbor2` (COSE-разбор) + `cryptography` (подписи) напрямую. **AES-256-GCM** для файлов at rest (`encryption_service.py`: `AESGCM` из `cryptography.hazmat`, уникальный nonce 12 байт на файл); `ENCRYPTION_MASTER_KEY` ровно 32 байта. RBAC: группы → подразделения + permissions, audit log. Frontend: React 18 + TypeScript + Ant Design + `@simplewebauthn/browser`, Vite. Nginx + TLS 1.3, Docker Compose.

**Backup [CODE VERIFIED]:** `backup.py` — SQLite online backup API → tar-архив → AES-256-GCM шифрование → файл `.gurnalu`; запуск: `python -m app.backup`; inspect-режим без расшифровки.

**Создание первого admin [CODE VERIFIED]:** `manage.py` — `gurnalu-manage create-admin <username> <password> [--email ...]`; WebAuthn требует secure context (https / localhost) — passkey step-2 после password.

### Technology Stack

Python, FastAPI, SQLite, SQLAlchemy, AES-256-GCM (cryptography), WebAuthn (CBOR/COSE), React, TypeScript, Ant Design, Nginx, Docker.

### CV Description

**Русский вариант (основной)**  
Self-hosted хранилище документов: ручная WebAuthn/passkey-верификация (CBOR/COSE), шифрование at rest AES-256-GCM, иерархический RBAC, audit log, TLS 1.3.  
Стек: Python, FastAPI, SQLite, WebAuthn, AES-256-GCM, React, Nginx, Docker.

**English version**  
**Secure Hierarchical Document Storage**  
Role: Author / Backend & Security Engineer | Sep 2026  
Self-hosted document store: manual WebAuthn/passkey verification (CBOR/COSE), AES-256-GCM encryption at rest, hierarchical RBAC, audit log, TLS 1.3.  
Stack: Python, FastAPI, SQLite, WebAuthn, AES-256-GCM, React, Nginx, Docker.

---

## 5.7 Mooving Pugach

### Project Overview

Система прогноза вероятных перемещений: «веер» маршрутов, точки прибытия и вероятности вместо одной линии. Три источника знания — доктрина, история, текущее наблюдение — сводятся в прогнозный слой.

### Context and Scope

- **Тип:** военный AI/ML, исследовательский
- **Период:** август 2026 — октябрь 2026 (git)
- **Статус:** DIS и MapForge работают; HSIS/OIS — заглушки; качество прогнозов не подтверждено

### Architecture

**DIS (Доктринальная база знаний) [CODE VERIFIED: port/610]:** FastAPI `:8001` (`docker-compose`, `api/__main__.py`), pydantic, Qdrant, Ollama embeddings (`qwen3-embedding:0.6b`), файловый fallback; **610 тестов** (DIS.md явно: "610 тестов"; 581 `def test_` в `tests/`, расширяются parametrize).  
**MapForge (Компилятор карт) [CODE VERIFIED: port/433]:** FastAPI `:8002` (`api/__main__.py DEFAULT_PORT=8002`), Python 3.12, geospatial: GDAL/PROJ, shapely, pyproj, rasterio, rioxarray, geopandas, H3, Typer CLI, кэш; **433 теста** (MAPFORGE.md: "433 теста зелёные"; 266 `def test_` × parametrize); требует системных GDAL+PROJ.  
**HSIS/OIS:** заглушки, кода нет; данные: исторические (VIINA, UCDP) и DeepStateMap-архив.  
**remote-dev:** Gateway `:8817` (`remote-dev/.env.example`: `DEV_AGENT_PORT=8817`) — отдаёт frontend + проксирует API всех сервисов.  
**Frontend:** React 19 + TypeScript + Vite + MapLibre GL; **11 вкладок**.  
**Infra:** Docker Compose (doctrine, qdrant), Cloudflare Tunnel (опционально).  
**Minimal start:** только DIS + frontend; MapForge — отдельно с системным GDAL.

### Technology Stack

Python 3.12, FastAPI, Qdrant, Ollama embeddings, React + TypeScript, MapLibre GL, GDAL, rasterio, geopandas, H3, Docker.

### CV Description

**Русский вариант (основной)**  
Вероятностное прогнозирование перемещений: retrieval-сервис доктрины (Qdrant + локальные эмбеддинги), геопространственный компилятор карт миссии (rasterio/geopandas/H3), визуализация вероятностей на React/MapLibre.  
Стек: Python, FastAPI, Qdrant, Ollama, React, MapLibre, GDAL, rasterio, geopandas, H3, Docker.

**English version**  
**Movement Forecasting & Decision-Support System**  
Role: Author / Backend & Geospatial Engineer | Aug 2026 – Oct 2026  
Probabilistic movement forecasting: doctrine retrieval service (Qdrant + local embeddings), geospatial mission-map compiler (rasterio/geopandas/H3), React/MapLibre probability visualization.  
Stack: Python, FastAPI, Qdrant, Ollama, React, MapLibre, GDAL, rasterio, geopandas, H3, Docker.

---

## 5.8 Radio Embedding Encoder

### Project Overview

Исследовательский ML-проект: корпус и contextual units → пары и hard negatives → fine-tuning sentence-embedding модели на базе `DeepPavlov/distilrubert-base-cased-conversational` → benchmark с аудитом утечек. **Независимый репозиторий без связи с Radio Embedding Factory или static-moov.**

### Context and Scope

- **Тип:** военный AI/ML, исследовательский
- **Период:** сентябрь 2026 (файлы; git отсутствует)
- **Роль:** Author / ML Engineer
- **Инвариант:** локальный, без внешних API

### Architecture

- **Dataset:** собственный парсинг 5 таблиц; 4 604 raw rows → 4 590 episodes → 19 072 contextual units; 155 `no_turns_detected`; 25 898 пар; консервативное разбиение текста без принудительного разрезания
- **Pairs:** positive / hard negative / easy negative с unit-wise лексиконом мата/сленга
- **Training:** sentence-transformers, собственные losses/callbacks, конфиги экспериментов, checkpoints
- **Experiments:** `baseline`, `exp_001_e1_w0` (E1), `exp_002_e4_w0` (E4); 3 сохранённых эксперимента
- **Benchmark v2:** `reviewed=false`, semantic positives `n_pos=0` → human review не проводился; **semantic-прирост не подтверждён**; метрики отражают proxy-separation внутри same-episode/hard-negative пар
- **Запуск:** на другой машине (путь модели содержит `миллитар` кириллицей); воспроизведение на HP не проверялось

### Results and Evaluation

| Benchmark | Метрика | Значение | Статус |
|---|---|---|---|
| v1 (`metrics.obsolete.json`) | Spearman baseline | 0.219 | **УСТАРЕЛ** |
| v1 (`metrics.obsolete.json`) | Spearman E1 | 0.439 | **УСТАРЕЛ** |
| v2 (`metrics.json`) | reviewed | false | текущий |
| v2 (`metrics.json`) | n_pos (semantic positives) | 0 | текущий |

**Не использовать v1 как актуальный результат.** v2 подтверждает proxy-separation, но не semantic quality improvement.

### Technology Stack

Python 3.12, sentence-transformers, PyTorch, Hugging Face Transformers, NumPy/SciPy, Matplotlib, openpyxl.

### CV Description

**Русский вариант (основной)**  
Доменная embedding-модель для шумной русской разговорной речи (сленг, мат): построение корпуса, генерация пар, hard-negative mining, fine-tuning (DeepPavlov/distilrubert), benchmark v2 с leakage audit.  
Стек: Python, PyTorch, sentence-transformers, Hugging Face Transformers.

**English version**  
**Russian Conversational Embedding Model**  
Role: Author / ML Engineer | Sep 2026  
Domain embedding model for noisy Russian conversational speech (slang, profanity): corpus construction, pair generation, hard-negative mining, fine-tuning (DeepPavlov/distilrubert), benchmark v2 with leakage audit.  
Stack: Python, PyTorch, sentence-transformers, Hugging Face Transformers.

---

## 5.9 Future War Simulator

### Project Overview

PoC переиспользуемого 3D-окружения для будущей симуляции роботов, техники, дронов и сенсоров. На момент анализа — ранний Unity-проект: пустая URP-сцена и спецификации. Игровой логики, AI и боевых механик нет.

### Context and Scope

- **Тип:** военный / личный R&D PoC
- **Период:** сентябрь 2026 (git)
- **Статус:** Unity-проект настроен, спецификации зафиксированы; симуляция **не реализована**

### Architecture

Unity 6000.5.3f1, URP 17.5, Input System, AI Navigation, Timeline, Visual Scripting. Только 2 tutorial-скрипта; собственного C# кода нет. Спецификация сцены и Unity Agent/MCP foundation spec.

### Technology Stack

Unity 6, URP, C#, Unity Input System, AI Navigation.

### CV Description

**Русский вариант (основной)**  
Ранний Unity 6/URP проект; разработаны спецификации переиспользуемой сцены для симуляции роботов/дронов/сенсоров и интеграции с Unity–agent/MCP. Игровой логики и симуляции нет.  
Стек: Unity 6, URP, C#.

**English version**  
**3D Simulation Environment PoC**  
Role: Author | Sep 2026  
Early-stage Unity 6/URP project; authored specs for reusable robot/drone/sensor simulation scene and Unity–agent/MCP integration. No gameplay or simulation implemented yet.  
Stack: Unity 6, URP, C#.

---

# Исключённые элементы

| Элемент | Причина |
|---|---|
| Zemelny | Frontend-демо со статическими данными; не portfolio entry. Возможный auxiliary frontend RadarTerra — не подтверждено |
| Food Inventory Matching | Явное решение об исключении |
| Gravum Assistant | Следов личного вклада в код нет |
| nlp_hak | Только участие в хакатоне; максимум одна строка |
| fish | Не инженерный результат |

---

# Сводный технологический профиль

| # | Технология | Категория | Группы проектов |
|---|---|---|---|
| 1 | Python | Language | все |
| 2 | FastAPI | Backend/API | G1 (AEA, Recommendation, RAG), G3 (Workspace, RadarTerra, ErikFreight, AI Creative, Remote Access, Crypto-Chat), G5 (SPEKTR, Pugach, static-moov, Factory, Gurnalu) |
| 3 | Django + DRF | Backend/API | G3 (JobPlace Analytic) |
| 4 | Node.js + Express | Backend | G3 (DevLink) |
| 5 | LangGraph | AI orchestration | G1 (AEA), G2 (Court Transcript), G3 (JobPlace Analytic) |
| 6 | LangChain | LLM framework | G2 (Court Transcript, Insurance RAG, Logistics RAG, Crypto-Chat) |
| 7 | OpenAI API (official) | LLM | G1 (AEA, Recommendation, RAG), G2 (Insurance RAG, Logistics RAG, Crypto-Chat), G3 (AI Creative), G5 (News Analyzer) |
| 8 | OpenAI-compatible / Cloudflare AI Gateway | LLM gateway | G3 (JobPlace — production gateway) |
| 9 | Ollama (local LLM) | Local LLM | G2 (Court Transcript), G3 (Workspace, RadarTerra, JobPlace Analytic ³), G5 (SPEKTR, static-moov, Pugach) |
| 10 | sentence-transformers / fastembed | Embeddings/ML | G1 (RAG), G2 (Image QC), G3 (JobPlace), G5 (SPEKTR, Encoder) ¹ |
| 11 | PyTorch | ML | G1 (RAG), G2 (Image QC), G5 (SPEKTR, Encoder) |
| 12 | Hugging Face Transformers | ML | G1 (RAG), G5 (SPEKTR, Encoder) |
| 13 | spaCy / MITIE | NLP | G2 (HR Bot), G4 (Telegram Corpus) |
| 14 | TensorFlow/Keras | DL | G2 (Image QC), G4 (Drone Research) |
| 15 | Qdrant | Vector DB | G1 (RAG), G3 (JobPlace, Workspace), G5 (SPEKTR, Pugach) ² |
| 16 | PostgreSQL | Database | G1 (AEA, Recommendation, RAG), G3 (JobPlace, Workspace, AI Creative, ErikFreight), G4 (Telegram Corpus), G5 (SPEKTR) |
| 17 | pgvector | DB extension | G1 (Recommendation), G5 (SPEKTR) |
| 18 | SQLite | Database | G3 (Remote Access, RadarTerra, Crypto-Chat), G5 (Gurnalu) |
| 19 | FAISS | Vector search | G2 (Insurance RAG, Logistics RAG) |
| 20 | RabbitMQ / Amazon MQ | Messaging | G1 (AEA, Recommendation) |
| 21 | AWS ECS/ECR/CloudWatch/Secrets Manager | Cloud | G1 (AEA, Recommendation, RAG) |
| 22 | Terraform | IaC | G1 (Recommendation, RAG) — **не AEA** |
| 23 | Docker / Docker Compose | Infrastructure | почти все |
| 24 | Bitbucket Pipelines / GitLab CI | CI/CD | G1 (AEA, Recommendation, RAG), G3 (JobPlace) |
| 25 | A2A + MCP | Agent protocols | G3 (RadarTerra) |
| 26 | Claude Agent SDK / Codex | Agent integration | G3 (DevLink, Remote Access) |
| 27 | WebAuthn (CBOR/COSE) | Security | G5 (Gurnalu) |
| 28 | AES-256-GCM | Security | G5 (Gurnalu) |
| 29 | Fernet | Security | G3 (Workspace) |
| 30 | GDAL/rasterio/geopandas/H3 | Geospatial | G5 (Pugach) |
| 31 | MapLibre GL | Mapping | G3 (RadarTerra), G5 (Pugach, static-moov) |
| 32 | OpenTelemetry | Observability | G3 (RadarTerra) |
| 33 | React + TypeScript | Frontend | G1 (AEA-related), G2 (Insurance RAG, Logistics RAG, Crypto-Chat), G3 (многие), G5 (Pugach, static-moov, Gurnalu ⁴) |
| 34 | Next.js | Frontend | G3 (Workspace) |
| 35 | Unity 6 + C# | Simulation | G5 (Future War Simulator) |
| 36 | Selenium | Scraping | G2 (Tax Corpus), G4 (Prozorro) |
| 37 | Telethon | Integration | G3 (JobPlace, AI Creative AdBot), G5 (SPEKTR) |
| 38 | Playwright + Tesseract OCR | CV/OCR | G3 (AI Creative) |

> ¹ Radio Embedding Factory объявляет `sentence-transformers` и `torch` как optional-зависимости группы `train`, но фактически не использует их: в `src/` нет ни одного импорта. Milestone 2–6 (обучение) не начаты.  
> ² RadarTerra (`тест/А2А, мсп`) использует только SQLite (`persistence.py`, `market/store.py`) — Qdrant не обнаружен. [CODE VERIFIED]  
> ³ JobPlace Analytic: Ollama как один из провайдеров в `apps/common/llm.py` (`_PROVIDERS = {"ollama": _ollama, "openai": _openai, "anthropic": _anthropic}`). [CODE VERIFIED]  
> ⁴ Gurnalu: React + TypeScript подтверждено через `frontend/package.json`. [CODE VERIFIED]

---

## Вопросы для ручной проверки

### Периоды и статус
1. Для проектов без git (AI Creative, Encoder, Delivery EDA, Gurnalu, News Analyzer, DevLink, Remote Access, ErikFreight) — реальные периоды работы, не даты файлов
2. JobPlace Analytic: публичный продукт с пользователями или pet-project? Работает ли `jobplace.com.ua`?
3. Future War Simulator: появилась ли симуляция позже описанного состояния? Связан ли `militar/дельта`?

### Метрики и публичность
4. Cyber Police: NDA-safe название для резюме?
5. Военные проекты: что можно публично упоминать, что заменить NDA-safe формулировками?

> **Примечание Encoder/Spearman:** значения 0.219 → 0.439 относятся к устаревшему benchmark v1 (`metrics.obsolete.json`); в benchmark v2 `reviewed=false`, `n_pos=0` — semantic quality improvement не подтверждён. Эти значения **не рекомендуются** для публичного CV без существенных оговорок; внутри документа сохранены как историческая запись.

### Технические детали для интервью
6. Unity/C#: реальный объём работы помимо настройки проекта и спецификаций?
7. Terraform (Recommendation Service, RAG Service): личное авторство Terraform-кода не подтверждено; в CV перечислять как часть технического стека, но не заявлять самостоятельную разработку IaC без уточнения.

---

*Документ создан 2026-11-25, обновлён 2026-11-26. Версия 1.3. Роли подтверждены пользователем — единственный AI/ML Engineer во всех проектах. Открытые вопросы см. в разделе «Вопросы для ручной проверки».*
