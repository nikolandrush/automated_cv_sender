# Master CV — Project Portfolio Report

Дата анализа: 2026-11-24. Основано на shallow inspection репозиториев (README, структура, точки входа, зависимости, Docker/CI, git-история). Приложение не запускалось, код не изменялся, секреты не читались.

## Как читать отчёт

- **Подтверждено кодом** — технология/компонент видны в исходниках, конфигурации или инфраструктуре.
- **Требует подтверждения** — роль, период, коммерческий статус, доля личного вклада, production-использование.
- Git-авторы `Nik`, `Mykola Andrushok`, `Николай Андрушок` — один человек (подтверждено).
- Для AI Event Assistant: sole AI Engineer, отвечавший за AI/ML-направление ExpoPlatform (подтверждено).
- Для Recommendation Service и RAG Service: зоны ответственности уточняются кандидатом.
- Метрики, пользователи, бизнес-эффект не выдумывались. Где нет подтверждения — раздел опущен.
- NDA-safe названия предложены для резюме; клиентские имена и внутренние домены не раскрываются.

## Индекс проектов

**ExpoPlatform (3 отдельных проекта, один коммерческий опыт):**
1. AI Event Assistant (ExpoPlatform)
2. Recommendation Service (ExpoPlatform)
3. RAG Service (ExpoPlatform)

**Другие проекты:**
4. MYKOLA AI
5. AI Creative Evaluator
6. JobPlace Analytic
7. JobPlace Workspace Platform
8. SPEKTR News Forecasting
9. News Analyzer (OSINT)
10. Mooving Pugach
11. Future War Simulator (env_war)
12. Delivery EDA / Forecast
13. Gurnalu Secure Storage
14. static-moov (radio-intercepts v2)
15. Radio Embedding Factory
16. Radio Embedding Encoder (profanity_fuck)
17. DevLink + Remote Access Control Center *(одна portfolio entry — два отдельных репозитория: Node.js/Express и Python/FastAPI)*
18. RadarTerra (A2A/MCP)
19. ErikFreight / Eric_logistik

**Не включены в портфолио:**
- Zemelny — frontend-демо со статическими данными; не является самостоятельным portfolio entry.
- Food Inventory Matching — исключён из портфолио.

> `news_forecasting` и `news_analizer` идут отдельно (пп. 8–9), как договорено.

---

## 1. AI Event Assistant

### A. Основная информация

- **Project Name:** AI Event Assistant
- **Suggested NDA-safe Name:** AI Event Assistant for an International Event Platform
- **Project Type:** Commercial (ExpoPlatform)
- **Period:** 2026-04-29 — 2026-09-02 (git)
- **My Role:** Sole AI Engineer responsible for the ExpoPlatform AI/ML direction — AI/ML architecture, model and library selection, AI component integration and development
- **Назначение:** чат-ассистент для участников выставок/мероприятий: отвечает на естественно-языковые вопросы по live-данным события.

### B. Project Overview

Сервис принимает вопросы участника, определяет тенант/событие, подтягивает данные клиентской БД и формирует ответ через LLM-оркестрацию. Архитектура построена как многослойный backend: auth, пулы подключений к БД клиентов, сессии, LangGraph-граф, SSE-стриминг и интеграция с отдельным recommendation-service через AMQP. Реализованы Stage 1–3 (инфраструктура, интеграция рекомендаций, entity queries / intent classification / SQL-модуль / grounding); Stage 4 прошёл ручное тестирование. README устарел и не отражает фактическое состояние реализации.

### C. Architecture & Engineering

- **API:** FastAPI, SSE-стриминг ответов, OAuth-валидация по клиентской таблице токенов.
- **Orchestration:** LangGraph `StateGraph` с `AsyncPostgresSaver`; состояние (`last_turn`, `pending`) сохраняется в PostgreSQL; идемпотентность по `turn_id` и сериализация конкурентных ходов.
- **Tenancy/DB:** ленивые per-database пулы (single-flight, LRU, idle expiry, глобальный лимит), кэшированная интроспекция схемы.
- **LLM:** GPT-4o-mini через `langchain-openai`; промпты и grounding в отдельных модулях; предусмотрена замена на локальную модель.
- **Integration:** AMQP over TLS (Amazon MQ) для recommendation-service: publish/await, `correlation_id` → future, prefetch, обработка ошибок и таймаутов.
- **Infra:** Docker Compose локально; AWS ECS/Fargate, ECR, CloudWatch, Secrets Manager, VPC; Bitbucket Pipelines.
- **Observability:** структурные startup-диагностики, per-turn trace, CloudWatch logs.
- **Tests:** 39 test-файлов, 704 test-функции; 928 тестовых случаев задокументировано в `doc/EP-42404_STATUS.md` для сборки `274e230`.

### D. Technology Stack

**Core Technologies**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | Backend | код, Dockerfile |
| FastAPI | Backend/API | HTTP + SSE | код |
| LangGraph | AI orchestration | граф диалога, checkpoints | код |
| PostgreSQL | Database | состояние сессий/чекпоинты | код, compose |
| OpenAI GPT-4o-mini | LLM | генерация ответов | зависимости, конфиг |
| RabbitMQ / Amazon MQ | Messaging | запросы к рекомендателю | код, AWS-конфиг |
| AWS ECS Fargate | Cloud | deployment | aws/, README |
| Docker | Infrastructure | локальный запуск/сборка | Dockerfile/compose |

**Additional Technologies:** `asyncpg`, `psycopg`, `pydantic`, `httpx`, `boto3`, `aio-pika`, `langchain-openai`, `pytest`, CloudWatch, Secrets Manager, ECR, Bitbucket Pipelines.

### E. Key Engineering Contributions

- Проектирование/реализация multi-tenant слоя: резолвинг тенанта, OAuth-проверка, изолированные пулы подключений и бюджет соединений.
- LangGraph-оркестрация с персистентным состоянием, идемпотентностью ходов и SSE-стримингом.
- Интеграция с внешним recommender-сервисом по AMQP: контракт сообщений, конкурентный consumer, таймауты и диагностика.
- Инфраструктурная упаковка в AWS ECS и стартовые диагностики для CloudWatch.
- Покрытие unit/integration тестами (39 файлов).

**Technical Ownership:** Единственный AI Engineer, отвечавший за AI/ML-направление ExpoPlatform: проектирование AI/ML-архитектуры, выбор моделей и библиотек, интеграция AI-компонентов, технический контроль разработки.

### F. Results

- Stage 1–3 реализованы: инфраструктура, AMQP-интеграция с recommendation-service, entity queries, intent classification, SQL-модуль, grounding, turn log.
- Stage 4: ручное тестирование проведено.
- Dev deployment подтверждён для сборки `274e230` (dev ALB, operational logs).
- Production deployment подтверждён операционными логами (`Broker connection established`, `RECOMMENDER READY` в prod task) и пользователем; `ENVIRONMENT=production` в `aws/ecs-task-definition.json`.
- 39 test-файлов, 704 функции; 928 тестовых случаев по `doc/EP-42404_STATUS.md`.

### G. Resume-Ready Description

**AI Event Assistant (Event-Tech Platform)**

Role: AI Engineer (sole AI/ML lead, ExpoPlatform)
Period: Apr 2026 – Sep 2026

**Overview:** Attendee-facing conversational assistant answering natural-language questions from live event data across multiple tenant databases.

**Key Contributions:**
- Built a multi-tenant FastAPI backend with OAuth tenant resolution, per-tenant connection pooling, and schema introspection.
- Implemented a LangGraph orchestration graph with PostgreSQL checkpointing, turn idempotency, and SSE streaming.
- Integrated a separate recommendation service over AMQP/TLS with correlation-ID request tracking, prefetch, and failure handling.
- Packaged and deployed the service on AWS ECS Fargate with CloudWatch diagnostics and Secrets Manager.

**Technology Stack:** Python, FastAPI, LangGraph, PostgreSQL, OpenAI GPT-4o-mini, RabbitMQ/Amazon MQ, AWS ECS, Docker.

---

## 2. Recommendation Service

### A. Основная информация

- **Project Name:** Recommendation Service (ExpoPlatform)
- **Suggested NDA-safe Name:** Real-Time Event Recommendation Platform
- **Project Type:** Commercial (требует подтверждения)
- **Period:** 2025-07-04 — 2026-08-14 (git)
- **My Role:** contributor; зона ответственности — online recommender, consumer, feature store, worker, postprocessor; точный объём участия в Conductor и инфраструктуре требует уточнения
- **Назначение:** online-рекомендации участникам мероприятий: другие участники, экспоненты, спонсоры, сессии, новости, группы, продукты.

### B. Project Overview

Очередь-based inference-сервис: получает запрос по RabbitMQ, загружает и кэширует данные события, фильтрует кандидатов по видимости/правам/бизнес-правилам, считает similarity по категориям, применяет штрафы и ранжирует. Перед inference стоит **Conductor**, который маршрутизирует запросы (passthrough / per-event hot queue / общая cold queue) и управляет жизненным циклом ECS-задач. Вокруг — testing suite, diagnostics tool и load-testing harness.

### C. Architecture & Engineering

- **Conductor:** FastAPI admin API + RabbitMQ consumer; маршрутизация, canary-процент, запуск/остановка Fargate-задач на время события, Prometheus-метрики.
- **Online Recommender:** worker на `pika`, репозитории категорий/эмбеддингов/продуктовых групп, кэш события, preprocessor → scoring → postprocessor, трассировка запроса.
- **Scoring:** category-overlap similarity, cosine distance models, параметры скоринга в БД; `pgvector` для эмбеддингов категорий; OpenAI-эмбеддинги.
- **Data:** PostgreSQL (SQLAlchemy/SQLModel), DuckDB/Pandas для аналитики/бенчмарков.
- **Infra:** Terraform-модули AmazonMQ, ECS, ECR, NLB, Route53, CloudWatch, IAM, Lambda, S3, SSM; Docker Compose; Bitbucket Pipelines.
- **Tools:** Streamlit diagnostics, async load-testing, integration testing suite.

### D. Technology Stack

**Core Technologies**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | сервисы и tooling | pyproject |
| RabbitMQ / Amazon MQ | Messaging | очередь запросов/ответов | код (`pika`) |
| PostgreSQL + pgvector | Database | события, скоринг, эмбеддинги | зависимости, код |
| FastAPI | Backend/API | Conductor admin API | код |
| AWS ECS Fargate | Cloud | hot-задачи на событие | Terraform, README |
| Terraform | IaC | AWS-инфраструктура | infra/modules |
| OpenAI embeddings | AI/ML | векторы категорий | зависимости/код |
| Pandas / NumPy | Data | загрузка и скоринг | код |

**Additional Technologies:** SQLAlchemy, SQLModel, DuckDB, Prometheus client, boto3, Streamlit, pytest, testcontainers, Ruff, mypy, Docker, Bitbucket Pipelines.

### E. Key Engineering Contributions

- Разработка online-inference: загрузка данных события, скоринг и постобработка рекомендаций.
- RabbitMQ consumer/worker, контракты запросов и ответов.
- Feature store и синхронизация эмбеддингов категорий.
- Участие в Conductor-маршрутизации и lifecycle hot-задач (требует уточнения по файлам).
- Инфраструктурная автоматизация AWS через Terraform и CI.

**Вклад:** online recommender, consumer, feature store, postprocessor, worker; участие в Conductor и инфраструктуре (требует уточнения по конкретным компонентам).

### F. Results

- Реализован queue-based online recommender с ранжированием по нескольким категориям сущностей.
- Реализованы Conductor, diagnostics, load-testing и integration-test контуры.
- Production-метрики/нагрузка не подтверждены.

### G. Resume-Ready Description

**Real-Time Event Recommendation Platform**

Role: Software / ML Engineer (contribution to be confirmed)
Period: Jul 2025 – Aug 2026

**Overview:** Queue-based recommendation engine serving personalised participant, exhibitor, session, and content recommendations for live events.

**Key Contributions:**
- Developed the online inference path: event data loading, candidate filtering, category-similarity scoring, penalty application, and ranking.
- Implemented RabbitMQ worker/consumer flows with correlation-ID tracking and failure handling.
- Worked on embedding synchronisation and feature/cache layers backed by PostgreSQL with pgvector.
- Contributed to AWS infrastructure modules (ECS, Amazon MQ, monitoring) and load/integration testing tools.

**Technology Stack:** Python, RabbitMQ/Amazon MQ, PostgreSQL, pgvector, FastAPI, AWS ECS, Terraform, Pandas/NumPy, OpenAI embeddings.

---

## 3. RAG Service

### A. Основная информация

- **Project Name:** RAG Service (ExpoAssistant)
- **Suggested NDA-safe Name:** Enterprise RAG Knowledge Assistant
- **Project Type:** Commercial (требует подтверждения)
- **Period:** 2026-02-24 — 2026-08-10 (git)
- **My Role:** contributor; зона ответственности — generation pipeline, retrieval, context builder, post-processor; точный объём участия в ingestion и инфраструктуре требует уточнения
- **Назначение:** ответы по внутренней базе знаний (Confluence) с ссылками на источники.

### B. Project Overview

Три независимых сервиса: ingestion (детект изменений Confluence → parse → chunk → embed → index), retrieval (hybrid search: dense + sparse BM25 + cross-encoder rerank) и generation (query analysis → retrieval → context building → LLM answer → post-processing). Ответы возвращаются с references; retrieval доступен только внутри VPC, публичная точка входа — generation service.

### C. Architecture & Engineering

- **Ingestion:** Confluence API, иерархические parent/child chunks, embeddings активной моделью, запись векторов в Qdrant и версий страниц в PostgreSQL; DynamoDB-лок для защиты от параллельных запусков.
- **Retrieval:** FastAPI, Qdrant (dense + sparse), BM25, cross-encoder reranking, parent context для child chunks.
- **Generation:** FastAPI, query analysis, context builder, LLM caller (OpenAI), post-processing, source attribution; stateless.
- **Models:** Qwen3-Embedding-4B, BAAI bge-m3, fastembed; sentence-transformers/torch.
- **Security:** caller-based service tokens, разделение internal/external caller, OAuth end-user контекст.
- **Infra:** Docker Compose (local/prod), AWS VPC, Secrets Manager, Bitbucket Pipelines; Terraform-модули (ECS, IAM и др.) в `infra/`.

### D. Technology Stack

**Core Technologies**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | все сервисы | код |
| Qdrant | Vector DB | dense/sparse индексы | код, compose |
| FastAPI | Backend/API | retrieval + generation | код |
| PostgreSQL | Database | версии страниц, метаданные | код |
| Confluence API | Integration | источник документов | atlassian-python-api |
| Sentence-Transformers / Torch | ML | эмбеддинги, reranking | requirements |
| OpenAI API | LLM | генерация ответа | requirements |
| Docker Compose | Infrastructure | локальный/prod запуск | compose |
| AWS (VPC, Secrets Manager) | Cloud | размещение и секреты | infra |

**Additional Technologies:** `qdrant-client`, `fastembed`, `transformers`, `boto3`, DynamoDB, `asyncpg`, `psycopg2`, `trafilatura`/BeautifulSoup, `httpx`, `pytest`.

### E. Key Engineering Contributions

- Generation pipeline: retrieval client, context builder, LLM call, post-processing и возврат источников.
- Retrieval: hybrid search и cross-encoder reranking.
- Интеграция ingestion → Qdrant/PostgreSQL, версионирование страниц.
- Конфигурация секретов и caller-токенов, разделение internal/external доступа.
- Docker/CI и документация API-контрактов.

**Вклад:** generation pipeline, retrieval, context builder, post-processor, source attribution; участие в ingestion и инфраструктуре (требует уточнения по конкретным компонентам).

### F. Results

- Реализован end-to-end RAG-пайплайн по Confluence с hybrid retrieval и references.
- Развёртывание разделено на internal retrieval и публичный generation entrypoint.
- Метрики качества/нагрузки не подтверждены.

### G. Resume-Ready Description

**Enterprise RAG Knowledge Assistant**

Role: AI / Backend Engineer (contribution to be confirmed)
Period: Feb 2026 – Aug 2026

**Overview:** Multi-service RAG system answering employee questions over Confluence with grounded source references.

**Key Contributions:**
- Built the generation pipeline: query analysis, retrieval orchestration, context construction, LLM invocation, and post-processing.
- Implemented hybrid retrieval combining dense vectors, sparse BM25, and cross-encoder reranking over Qdrant.
- Integrated Confluence ingestion with hierarchical chunking, embeddings, page versioning, and ingestion locking.
- Added caller-based authentication, internal/external service separation, and containerised deployment.

**Technology Stack:** Python, FastAPI, Qdrant, PostgreSQL, Confluence API, Sentence-Transformers, OpenAI, Docker, AWS.

## 4. MYKOLA AI

### A. Основная информация

- **Project Name:** MYKOLA AI
- **Suggested NDA-safe Name:** Local-First Voice Assistant
- **Project Type:** Personal / R&D PoC (требует подтверждения)
- **Period:** 2026-09-05 — 2026-09-19 (git)
- **My Role:** основной автор (5 коммитов `Mykola AI`, 3 `Nik`; требует подтверждения)
- **Назначение:** локальный голосовой ассистент с акцентом на приватность: обработка звука и логика — на устройстве пользователя.

### B. Project Overview

PoC домашнего голосового ассистента: непрерывный аудиопоток с микрофона проходит через VAD, детекторы хлопков и wake word, затем активирует диалог. Реализованы аудиослой, калибровка помещения/оборудования, десктопный UI на Qt и машина состояний активации. На момент анализа реализована Phase 0/1; STT, TTS и локальная LLM заявлены в планах, но ещё не подключены (чат работает через mock-провайдер).

### C. Architecture & Engineering

- **Audio:** единый canonical input stream через `sounddevice`/PortAudio, ресемплинг, нормализация, VAD (WebRTC), детектор хлопков, адаптер openWakeWord (ONNX).
- **Activation:** машина состояний LOCAL / LOCAL_WEB / EXTERNAL; параметры активации конфигурируемы; тройной хлопок исключён архитектурным решением.
- **Calibration:** акустический бенчмарк оборудования и помещения, сравнение триггеров, профиль и рекомендации.
- **UI:** PySide6/Qt, три слоя — чат, простой мастер настройки, расширенные настройки с диагностикой; карточки accept/reject для изменений конфигурации.
- **Config/diagnostics:** YAML-конфиг, метрики, события, cli (`run.sh`), 20 test-файлов.
- **LLM:** целевая локальная модель (Qwen3.5 4B Q4 baseline в спецификации) и Ollama как допустимый runtime; в коде ещё не интегрирована.

### D. Technology Stack

**Core Technologies**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.11 | Language | PoC runtime | pyproject |
| PySide6 / Qt | Desktop UI | интерфейс ассистента | код |
| sounddevice / PortAudio | Audio I/O | захват и воспроизведение | код |
| NumPy / SciPy | DSP | обработка сигналов | зависимости |
| WebRTC VAD | Audio ML | детекция речи | зависимость |
| openWakeWord + ONNX Runtime | Audio ML | wake word | код |
| YAML config | Configuration | профили и настройки | код |
| pytest | Testing | 20 test-файлов | tests |

**Additional Technologies:** `webrtcvad-wheels`, Qt widgets, локальный toolchain Python, PulseAudio/BlueZ (среда), планируемые Ollama/STT/TTS — **не подтверждены как реализованные**.

### E. Key Engineering Contributions

- Архитектура локального аудиопаиплайна с единым потоком для нескольких детекторов.
- Реализация VAD, clap-детекции и адаптера wake word.
- Машина активации и конфигурируемые профили.
- Акустическая калибровка оборудования/помещения и диагностика.
- Десктопный UI с мастером настройки и безопасным применением изменений.
- Набор тестов для аудио, активации, калибровки и UI.

### F. Results

- Работающий Phase 0/1 PoC: захват звука, детекция, активация, UI, калибровка.
- Проверено на Ubuntu 20.04 с CPU-only и Bluetooth-колонкой (по README).
- STT/TTS/LLM — запланированы, не реализованы.

### G. Resume-Ready Description

**Local-First Voice Assistant (MYKOLA AI)**

Role: Author / Audio & Systems Engineer
Period: Sep 2026

**Overview:** Privacy-first voice assistant PoC running entirely on a local CPU-only device.

**Key Contributions:**
- Designed a single-stream audio pipeline shared by VAD, clap detection, and wake-word detectors.
- Implemented activation state machine, configurable acoustic profiles, and device/room calibration.
- Built a PySide6 desktop UI with guided setup, diagnostics, and explicit user approval for config changes.
- Covered audio processing, activation, and calibration with an automated test suite.

**Technology Stack:** Python, PySide6/Qt, sounddevice/PortAudio, NumPy/SciPy, WebRTC VAD, openWakeWord, ONNX Runtime.

---

## 5. AI Creative Evaluator

### A. Основная информация

- **Project Name:** AI Creative Evaluator
- **Suggested NDA-safe Name:** LLM-Based Creative Quality Evaluation Service
- **Project Type:** Personal / Product MVP (требует подтверждения)
- **Period:** ~май 2026 (по датам файлов; git отсутствует)
- **My Role:** требует подтверждения (архив без git-истории)
- **Назначение:** REST-сервис оценки качества юмора/креатива по 0–100 шкале с объяснением и анализом аудитории.

### B. Project Overview

Сервис принимает текст, URL изображения или base64, при необходимости делает скриншот страницы и OCR, затем оценивает контент через LLM-as-a-Judge по девяти взвешенным критериям. Дополнительно может анализировать соответствие аудитории, вести историю оценок и поддерживать батч-ранжирование. В репозитории также есть отдельный Telegram AdBot и web UI.

### C. Architecture & Engineering

- **API:** FastAPI, API-key auth, `/evaluate`, `/evaluate/batch`, история, контекстные профили, health; request-id middleware.
- **Evaluation:** `judge` вызывает OpenAI со structured output (Pydantic-схема); итоговый score считается детерминированно в Python из 9 весов, LLM не выполняет арифметику.
- **Media:** Playwright для скриншота страницы, Pillow + pytesseract для OCR; vision-модель для изображений.
- **Data:** SQLAlchemy + Alembic + PostgreSQL; таблицы evaluations, chat, adbot, API keys, improved variants.
- **AdBot:** отдельный Telethon-раннер и reply analyzer (профиль `adbot` в compose).
- **UI:** встроенные HTML-страницы чата/проверки; Docker Compose (db + api + adbot).
- **Tests:** 8 test-файлов, покрывают scoring, judge, API, contexts, audience fit.

### D. Technology Stack

**Core Technologies**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | backend | pyproject |
| FastAPI | Backend/API | REST + UI | код |
| OpenAI API | LLM | judge + vision | код |
| Pydantic | Validation | structured LLM output | код |
| SQLAlchemy + Alembic | Database/ORM | PostgreSQL-схема и миграции | код |
| PostgreSQL | Database | оценки, история, ключи | compose |
| Playwright | Automation | скриншоты страниц | зависимости |
| Tesseract OCR | CV/OCR | извлечение текста изображений | зависимости |
| Telethon | Integration | Telegram AdBot | код |
| Docker Compose | Infrastructure | локальный запуск | compose |

**Additional Technologies:** Pillow, httpx, uvicorn, pytest, Ruff, HTML/CSS/JS UI. `aiofiles` объявлен, практическое использование требует проверки.

### E. Key Engineering Contributions

- Дизайн схемы оценки: 9 критериев, фиксированные веса, детерминированная агрегация.
- LLM-as-a-Judge со structured output и валидацией.
- Пайплайн изображение → скриншот → OCR → анализ.
- REST API, история оценок, батч-ранжирование, контекстные профили.
- Telegram AdBot и интеграция с БД.
- Docker-упаковка и миграции.

### F. Results

- Реализован рабочий API оценки контента и web-интерфейс.
- Публичный live-домен указан в README (`jobplace.com.ua`); доступность и production-статус требуют подтверждения.
- Метрики качества оценки не подтверждены.

### G. Resume-Ready Description

**LLM-Based Creative Quality Evaluation Service**

Role: Author / AI Engineer (to be confirmed)
Period: 2026

**Overview:** API service scoring humour and ad creative quality with LLM-as-a-Judge, OCR, and audience-fit analysis.

**Key Contributions:**
- Designed a deterministic 9-criterion scoring model with configurable weights and structured LLM outputs.
- Built the evaluation pipeline including page screenshots, OCR text extraction, and vision-model analysis.
- Implemented a FastAPI service with API-key auth, batch ranking, evaluation history, and context profiles.
- Added a Telegram AdBot and containerised the stack with PostgreSQL and Alembic migrations.

**Technology Stack:** Python, FastAPI, OpenAI API, Pydantic, SQLAlchemy, PostgreSQL, Playwright, Tesseract, Telethon, Docker.

---

## 6. JobPlace Analytic

### A. Основная информация

- **Project Name:** JobPlace Analytic
- **Suggested NDA-safe Name:** AI Labor-Market Analytics Platform
- **Project Type:** Commercial / Product (требует подтверждения)
- **Period:** 2026-04-20 — 2026-10-18 (git)
- **My Role:** основной автор (216 коммитов `Nik` + 2 `Николай Андрушок`)
- **Назначение:** аналитика рынка труда Украины: вакансии, резюме, география, зарплаты, проверка работодателей, AI-консультант и forecasting.

### B. Project Overview

Платформа агрегирует вакансии и публичные резюме из Telegram, work.ua, Lobby X, djinni и других источников, нормализует и геокодирует данные, строит аналитику и карту. Поверх данных работают AI Chat и Advisor с LangGraph, а также слой forecasting, ищущий lagged-корреляции между новостными событиями и изменениями рынка. LLM используется для интерпретации, но не является источником истины: бизнес-логика и данные остаются в backend.

### C. Architecture & Engineering

- **Backend:** Django + DRF, PostgreSQL, Qdrant, fastembed; приложения по доменам (vacancies, candidates, employers, dashboard, advisor, ai_flow, correlation, forecasting, outreach, events).
- **Data ingestion:** Telethon для Telegram-каналов, HTML/API-скраперы work.ua, Lobby X, djinni; нормализация, дедупликация, геокодинг, EDR/DOU-проверка работодателей, fuzzy matching.
- **AI:** LangGraph workflows с типизированным state и checkpointing (Postgres/SQLite); LLM-провайдер OpenAI-совместимый (production — Cloudflare AI Gateway); Ollama как fallback; RAG-advisor по собственным данным; Qdrant retrieval.
- **Forecasting:** Bayesian Beta-prior движок, корреляции событий и рынка с временным лагом, импорт daily clusters из news-системы.
- **Security:** LLM не генерирует SQL, узкие read-only tools, server-side validation, rate limiting, allow-list категорий.
- **Infra:** Docker Compose (app, scheduler, postgres, qdrant, cloudflared, scam-classifier), Traefik/VPS, GitLab CI; scheduler для периодических pipeline.
- **Tests:** 14 test-файлов в приложениях.

### D. Technology Stack

**Core Technologies**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python | Language | backend | requirements |
| Django + DRF | Backend/API | веб-приложение и API | код |
| PostgreSQL | Database | основное хранилище | код, compose |
| Qdrant + fastembed | Vector search | semantic search / RAG | код |
| LangGraph | AI orchestration | AI Chat / Advisor workflows | код |
| OpenAI-compatible LLM | LLM | интерпретация и ответы | docs, код |
| Telethon | Integration | сбор вакансий из Telegram | код |
| Pandas / PyArrow / SciPy | Data/ML | EDR-индекс, корреляции | requirements |
| Docker / GitLab CI | Infrastructure | deployment | compose, docs |

**Additional Technologies:** BeautifulSoup/lxml, rapidfuzz, Chart.js, Leaflet, Cloudflare Tunnel, Traefik, Poetry? (нет), pytest, gunicorn. Ollama — fallback, не production.

### E. Key Engineering Contributions

- End-to-end агрегация и нормализация вакансий/резюме из разнородных источников.
- Доменная модель и API платформы, география и аналитические срезы.
- AI Chat + Advisor на LangGraph с ограничением полномочий LLM и read-only tools.
- RAG по собственным данным через Qdrant/fastembed.
- Forecasting-слой: Bayesian-корреляции событий и рынка.
- Docker/CI deployment и scheduler.

### F. Results

- Работающий продукт с публичным доменом `jobplace.com.ua` (по документации).
- Реализованы агрегация, аналитика, карта, AI-чат, advisor, verification, forecasting.
- Пользовательские/бизнес-метрики не подтверждены.

### G. Resume-Ready Description

**AI Labor-Market Analytics Platform**

Role: Lead / Full-Stack AI Engineer
Period: Apr 2026 – Oct 2026

**Overview:** Labor-market intelligence platform combining multi-source vacancy/resume aggregation, geospatial analytics, and LLM-driven exploration of the Ukrainian job market.

**Key Contributions:**
- Built ingestion pipelines for Telegram channels and job boards with normalization, deduplication, and geocoding.
- Developed Django/DRF domain APIs, analytics, employer verification, and an interactive map dashboard.
- Implemented LangGraph-based AI Chat and RAG Advisor with strict server-side validation and read-only tools.
- Added a Bayesian forecasting layer correlating news events with labor-market shifts.
- Deployed the stack with Docker, Traefik, GitLab CI, and scheduled pipelines.

**Technology Stack:** Python, Django/DRF, PostgreSQL, Qdrant, fastembed, LangGraph, OpenAI-compatible LLM, Telethon, Pandas, Docker.

---

## 7. JobPlace Workspace Platform

### A. Основная информация

- **Project Name:** JobPlace Workspace Platform
- **Suggested NDA-safe Name:** Multi-Tenant AI Workspace Platform
- **Project Type:** Commercial / Greenfield Product (требует подтверждения)
- **Period:** 2026-06-29 — 2026-09-23 (git)
- **My Role:** основной автор (61 коммит `Nik` + 1 `Николай Андрушок`)
- **Назначение:** платформа рабочих пространств: собственная БД клиента, документы, задачи, messenger и AI-агенты.

### B. Project Overview

Greenfield-продукт, где каждый клиент получает изолированное workspace с отдельной tenant-БД. Внутри — документы/wiki, задачи, таблицы, messenger и AI-агенты с policy-ограничениями; ingestion-пайплайн парсит документы и строит контекстный индекс. Отдельно от JobPlace Analytic, интеграция планируется только через агента.

### C. Architecture & Engineering

- **Backend:** FastAPI, сервисы platform / tenant / ingestion / agent_runtime / validator_policy / messenger; Alembic; PostgreSQL `platform_db` + отдельная БД на tenant.
- **Frontend:** Next.js (App Router), TypeScript, Tailwind, shadcn/ui.
- **AI:** OpenAI-совместимый LLM-интерфейс (mock → Ollama → внешние API), Qdrant для semantic search/context index, parser agent.
- **Documents:** trafilatura, Selenium, pypdf, python-docx, openpyxl; импорт XLSX/CSV в БД.
- **Auth/Security:** JWT, Google OAuth, bcrypt, Fernet-шифрование секретов, policy-слой для агентов, rate limiting, тесты на injection.
- **Realtime:** WebSocket messenger.
- **Infra:** Docker Compose (postgres, qdrant, ollama, backend, frontend, cloudflared, db-backup), регулярные pg_dump, Cloudflare Tunnel.
- **Tests:** 40 test-файлов.

### D. Technology Stack

**Core Technologies**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python | Language | backend | requirements |
| FastAPI | Backend/API | platform services | код |
| PostgreSQL | Database | platform + tenant DB | код, compose |
| Qdrant | Vector DB | context/semantic index | код |
| Next.js + TypeScript | Frontend | workspace UI | frontend |
| Tailwind + shadcn/ui | Frontend | UI-компоненты | package.json |
| JWT + Google OAuth | Auth | аутентификация | код |
| WebSocket | Realtime | messenger | код |
| Docker Compose | Infrastructure | локальный/prod запуск | compose |

**Additional Technologies:** SQLAlchemy, Alembic, bcrypt, cryptography/Fernet, trafilatura, Selenium, pypdf, python-docx, openpyxl, pytest, Cloudflare Tunnel. Ollama — один из режимов LLM, не единственный.

### E. Key Engineering Contributions

- Мульти-тенантная архитектура: platform DB + изолированная БД на workspace.
- Сервисные границы и API для platform/tenant/ingestion/agent runtime.
- Parser agent и ingestion документов (PDF/DOCX/XLSX/веб).
- Context index в Qdrant и semantic search.
- Policy-слой и security-инварианты для AI-агентов.
- Realtime messenger, auth, backup-контур, Docker deployment.

### F. Results

- Реализован greenfield-продукт с backend, frontend, multi-tenant БД, агентами и messenger.
- 40 test-файлов, включая security/injection и tenant-изоляцию.
- Production-метрики и число тенантов не подтверждены.

### G. Resume-Ready Description

**Multi-Tenant AI Workspace Platform**

Role: Lead Backend / AI Platform Engineer
Period: Jun 2026 – Sep 2026

**Overview:** Greenfield workspace platform giving each client an isolated tenant database, documents, tasks, messaging, and governed AI agents.

**Key Contributions:**
- Designed multi-tenant storage with a platform database plus per-workspace PostgreSQL databases.
- Built FastAPI services for tenancy, ingestion, agent runtime, policy validation, and messaging.
- Implemented document ingestion and a Qdrant-backed context index for semantic retrieval.
- Added JWT/Google OAuth, encrypted secrets, WebSocket messenger, and backup automation.
- Enforced agent security policies and validated them with integration tests.

**Technology Stack:** Python, FastAPI, PostgreSQL, Qdrant, Next.js, TypeScript, Tailwind, JWT, WebSocket, Docker.

---

## 8. SPEKTR News Forecasting

### A. Основная информация

- **Project Name:** SPEKTR — News Forecasting Pipeline
- **Suggested NDA-safe Name:** News Event Forecasting Pipeline
- **Project Type:** Research / Internal (требует подтверждения)
- **Period:** 2026-05-12 — 2026-07-03 (git)
- **My Role:** основной автор (141 коммит `Nik`)
- **Назначение:** сбор новостей → кластеризация событий → temporal trends → argument map → LLM-отчёты и прогнозы.

### B. Project Overview

Модульный аналитический pipeline: собирает статьи из GDELT, MediaCloud и Telegram, нормализует и дедуплицирует их, кластеризует по дням, строит связи между кластерами и временные тренды, формирует argument map и аналитические отчёты. Поверх — dashboard и forecasting-слой со сценариями и вероятностями.

### C. Architecture & Engineering

- **Ingestion:** GDELT, MediaCloud, Telegram (Telethon); raw → normalized → cleaning/language detection → topic filter/entity extraction.
- **Processing:** эмбеддинги (sentence-transformers/torch), кластеризация, `daily_clusters`, cross-day links, `temporal_trends`, argument nodes/edges.
- **LLM:** Ollama (`qwen2.5:14b` для тяжёлых фаз), кластерные summary и отчёты на украинском; keyword-first классификация с LLM-fallback.
- **Storage:** PostgreSQL + pgvector, Qdrant для векторного поиска кластеров.
- **Dashboard/API:** FastAPI, статический frontend (HTML/JS), API для кластеров, трендов, отчётов, карт и сценариев.
- **Scheduling:** APScheduler, набор daily-скриптов (forecast cards, scenarios, backtests, retro, maps).
- **Infra:** Docker Compose (postgres/pgvector, qdrant, pgadmin, app, cloudflared), Alembic.
- **Tests:** pytest-набор в `tests/`.

### D. Technology Stack

**Core Technologies**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | pipeline/backend | pyproject |
| PostgreSQL + pgvector | Database | события, кластеры, векторы | зависимости, compose |
| Qdrant | Vector DB | поиск по кластерам | код |
| Sentence-Transformers / Torch | ML | эмбеддинги | зависимости |
| Ollama (Qwen2.5) | LLM | summary, отчёты, классификация | код, README |
| FastAPI | Backend/API | dashboard API | код |
| APScheduler | Scheduling | ежедневные пайплайны | зависимости |
| GDELT / MediaCloud / Telethon | Data sources | сбор новостей | код |
| Docker Compose | Infrastructure | локальный/prod запуск | compose |

**Additional Technologies:** spaCy, Transformers, fastText, langdetect, trafilatura, BeautifulSoup/lxml, pandas, SQLAlchemy/asyncpg, Alembic, Typer, structlog, Cloudflare Tunnel.

### E. Key Engineering Contributions

- Дизайн и реализация многоэтапного news pipeline (ingest → normalize → cluster → trends → reports).
- Интеграции GDELT, MediaCloud и Telegram.
- Кластеризация и дедупликация новостей, векторный индекс в Qdrant.
- LLM-суммаризация и генерация отчётов через локальный Ollama.
- Forecasting/scenario-слой и ежедневные batch-скрипты.
- Dashboard/API и Docker-инфраструктура.

### F. Results

- Реализован end-to-end pipeline и dashboard.
- Есть backtest/forecast-скрипты и сценарии; качество прогнозов не подтверждено.
- Метрики объёма данных и точности не подтверждены.

### G. Resume-Ready Description

**News Event Forecasting Pipeline (SPEKTR)**

Role: Author / ML & Data Engineer
Period: May 2026 – Jul 2026

**Overview:** End-to-end pipeline turning multilingual news into clustered events, temporal trends, argument maps, and LLM-generated forecasts.

**Key Contributions:**
- Built ingestion adapters for GDELT, MediaCloud, and Telegram with normalization and language detection.
- Implemented embedding-based clustering, cross-day event linking, and temporal trend extraction.
- Integrated a local Ollama LLM for cluster summaries, classifications, and analytical reports.
- Developed a FastAPI dashboard and daily scheduled pipelines for forecasts, scenarios, maps, and backtests.
- Deployed PostgreSQL/pgvector, Qdrant, and services with Docker Compose.

**Technology Stack:** Python, PostgreSQL, pgvector, Qdrant, Sentence-Transformers, Ollama, FastAPI, GDELT, MediaCloud, Telethon, Docker.

---

## 9. News Analyzer (OSINT)

### A. Основная информация

- **Project Name:** News Analyzer (OSINT)
- **Suggested NDA-safe Name:** Automated OSINT News Briefing Tool
- **Project Type:** Personal / Research (требует подтверждения)
- **Period:** август 2025 (даты файлов; git отсутствует)
- **My Role:** требует подтверждения
- **Назначение:** сбор новостей с украинских сайтов, отбор значимых материалов и генерация аналитической сводки.

### B. Project Overview

CLI-инструмент: собирает новости с `ukr.net` и тематических разделов за заданный интервал, парсит время публикации, отправляет материалы в OpenAI с OSINT-промптом и формирует текстовый отчёт для руководства. Есть отдельные модули scraper / analyzer / report generator и конфигурация источников.

### C. Architecture & Engineering

- **Scraper:** `requests` + BeautifulSoup + lxml, разбор HTML, нормализация времени и украинских дат.
- **Analyzer:** OpenAI API, батчи, задержки между запросами, промпт с критериями отбора (геополитика, экономика, военные операции).
- **Reporting:** генерация `.txt`-отчётов с датой/временем в `reports/`.
- **Config:** список URL, `HOURS_BACK`, модель OpenAI, валидация конфигурации.
- **Execution:** последовательный CLI (`main.py`), логирование, обработка ошибок.
- **Limitations:** нет БД, веб-интерфейса, оркестратора, тестов и контейнеризации.

### D. Technology Stack

**Core Technologies**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | CLI-приложение | код |
| requests | HTTP | загрузка страниц | код |
| BeautifulSoup + lxml | Parsing | HTML-скрапинг | код |
| OpenAI API | LLM | анализ и сводка | код |
| Regex/datetime | Text processing | парсинг времени | код |

**Additional Technologies:** urllib3, certifi, chardet (заявлены в requirements; практическое использование ограничено).

### E. Key Engineering Contributions

- Скрапер новостных сайтов с извлечением времени публикации.
- Промпт-инжиниринг для OSINT-отбора и суммаризации.
- Батчевая обработка и генерация отчётов.
- Конфигурация источников и валидация параметров.

### F. Results

- Сформирован набор текстовых отчётов за август 2025.
- Метрики качества/покрытия не подтверждены.

### G. Resume-Ready Description

**Automated OSINT News Briefing Tool**

Role: Author (to be confirmed)
Period: Aug 2025

**Overview:** CLI pipeline collecting Ukrainian news, filtering relevant items with an LLM, and producing analytical briefings.

**Key Contributions:**
- Built a configurable scraper for news portals with publication-time normalization.
- Designed OSINT-oriented prompts and batched OpenAI analysis.
- Implemented report generation and configuration validation.

**Technology Stack:** Python, requests, BeautifulSoup, lxml, OpenAI API.

## 10. Mooving Pugach

### A. Основная информация

- **Project Name:** Mooving Pugach
- **Suggested NDA-safe Name:** Movement Forecasting & Decision-Support System
- **Project Type:** Research / Internal (требует подтверждения)
- **Period:** 2026-08-11 — 2026-10-24 (git)
- **My Role:** основной автор (требует подтверждения по git-алиасам)
- **Назначение:** система прогноза вероятных перемещений: «веер» маршрутов, точки прибытия и вероятности вместо одной линии.

### B. Project Overview

Проект разделяет знание на три независимых источника — доктрину, историю и текущее наблюдение — и сводит их в прогнозный слой с картой будущего. Реализованы два сервиса: DIS (доктринальная база знаний с retrieval) и MapForge (компилятор карт миссии); HSIS и OIS заявлены как заглушки. Frontend — интерактивная карта с несколькими вкладками, сервисы общаются по HTTP и не импортируют код друг друга.

### C. Architecture & Engineering

- **DIS:** FastAPI, pydantic, Qdrant, embeddings через локальный Ollama (`qwen3-embedding:0.6b`), файловый fallback-индекс; 610 тестов по README.
- **MapForge:** Python 3.12, geospatial stack (GDAL/PROJ, shapely, pyproj, rasterio, rioxarray, geopandas, H3), FastAPI + Typer, кэш, OSM/weather extras; 433 теста по README.
- **HSIS/OIS:** заглушки, кода нет (по README).
- **Frontend:** React 19 + TypeScript + Vite + MapLibre GL.
- **Infra:** Docker Compose (doctrine, qdrant), Cloudflare Tunnel, remote-dev gateway как единый origin.
- **Data:** доктринальные документы → retrieval-корпус; исторические данные (VIINA, UCDP) в research-слое.

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | backend/geospatial | pyproject |
| FastAPI | Backend/API | DIS, MapForge | код |
| Qdrant | Vector DB | поиск по доктрине | код/compose |
| Ollama embeddings | ML | эмбеддинги | compose/код |
| React + TypeScript | Frontend | карта/UI | package.json |
| MapLibre GL | Mapping | визуализация | package.json |
| GDAL/PROJ, rasterio, geopandas, H3 | Geospatial | компиляция карт | pyproject |
| Docker Compose | Infrastructure | локальный стек | compose |

**Additional:** pydantic, Typer, APScheduler, DuckDB, Pillow, pytest, Cloudflare Tunnel, Vite.

### E. Key Engineering Contributions

- Сервисная архитектура с жёсткими границами (HTTP, без общих импортов).
- DIS: доктринальный retrieval на Qdrant + локальных эмбеддингах.
- MapForge: геопространственный компилятор карт и API.
- Frontend-карта с маршрутами/вероятностями.
- Docker/Cloudflare-инфраструктура и тестовые наборы.

### F. Results

- Работают DIS и MapForge; HSIS/OIS не реализованы.
- Заявлены 610 и 433 теста соответственно (по README); прогон не выполнялся.
- Качество прогнозов не подтверждено.

### G. Resume-Ready Description

**Movement Forecasting & Decision-Support System**

Role: Author / Backend & Geospatial Engineer (to be confirmed)
Period: Aug 2026 – Oct 2026

**Overview:** Decision-support platform combining doctrine retrieval, historical analysis, and live observation into probabilistic movement forecasts.

**Key Contributions:**
- Designed independently deployable services with strict HTTP boundaries.
- Built a doctrine Qdrant retrieval service using local Ollama embeddings.
- Developed a geospatial mission-map compiler (rasterio, geopandas, H3, FastAPI).
- Created a React/MapLibre frontend for probabilistic routes and arrival heatmaps.
- Containerised the stack and exposed it through a Cloudflare Tunnel.

**Technology Stack:** Python, FastAPI, Qdrant, Ollama embeddings, React, TypeScript, MapLibre, GDAL, rasterio, geopandas, Docker.

---

## 11. Future War Simulator (env_war)

### A. Основная информация

- **Project Name:** Future War Simulator (env_war)
- **Suggested NDA-safe Name:** 3D Simulation Environment PoC
- **Project Type:** Personal / R&D (требует подтверждения)
- **Period:** 2026-09-05 — 2026-09-09 (git)
- **My Role:** автор репозитория (требует подтверждения)
- **Назначение:** PoC переиспользуемого 3D-окружения для будущей симуляции роботов, техники, дронов и сенсоров.

### B. Project Overview

На момент анализа это **ранний Unity-проект**: пустая URP-сцена, настройки рендера, spec-документы по построению окружения и интеграции Unity с агентскими/MCP-инструментами. Игровой логики, симуляции, AI или боевых механик в коде нет. Отдельно в `my/militar/дельта` лежит web-PoC тактической карты/NATO-символики, но он не входит в этот репозиторий и не подтверждён как интегрированный.

### C. Architecture & Engineering

- **Engine:** Unity 6000.5.3f1, URP 17.5, Input System, AI Navigation, Timeline, Visual Scripting.
- **Repo:** Unity project skeleton, `Packages/manifest.json`, ProjectSettings, одна SampleScene.
- **Code:** только 2 tutorial-скрипта (`Readme.cs`, `ReadmeEditor.cs`); собственного C# кода нет.
- **Docs:** спецификация сцены (роботы, техника, дроны, сенсоры, погода), спецификация Unity Agent/MCP foundation, session log.
- **Ops:** скрипт установки Unity Hub, правила log+commit+push.

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Unity 6 (6000.5.3f1) | Engine | 3D-сцена | ProjectVersion |
| URP | Rendering | pipeline | manifest |
| C# | Language | Unity-скрипты | Assets |
| Unity Input System | Input | управление | manifest |
| AI Navigation | Simulation | NavMesh | manifest |
| Git | VCS | версионирование | .git |

**Additional:** Unity Timeline, Visual Scripting, Unity Hub install script. Сторонние ассеты не подтверждены (в логе упоминается блокер импорта).

### E. Key Engineering Contributions

- Настройка Unity-проекта и URP-окружения.
- Проектирование требований к переиспользуемой сцене для симуляции.
- Спецификация интеграции Unity с агентскими/MCP-инструментами.
- Воспроизводимая установка окружения и workflow логирования.

### F. Results

- Создан и настроен Unity-проект; спецификации зафиксированы.
- Симуляция/геймплей/AI **не реализованы**.
- Не заявлять как работающий симулятор.

### G. Resume-Ready Description

**3D Simulation Environment PoC**

Role: Author (to be confirmed)
Period: Sep 2026

**Overview:** Early-stage Unity environment PoC intended as a reusable base for robotics and multi-agent simulation.

**Key Contributions:**
- Set up a Unity 6/URP project with input, navigation, and rendering configuration.
- Authored technical specifications for scene construction and Unity–agent/MCP integration.
- Documented a reproducible environment setup and commit workflow.

**Technology Stack:** Unity 6, URP, C#, Unity Input System, AI Navigation, Git.

---

## 12. Delivery EDA / Forecast

### A. Основная информация

- **Project Name:** Delivery EDA / 24-hour Delivery Forecast
- **Suggested NDA-safe Name:** Local Delivery Volume Forecasting Tool
- **Project Type:** Personal / Internal Analytics (требует подтверждения)
- **Period:** 2026-09-07 (даты файлов; git отсутствует)
- **My Role:** требует подтверждения
- **Назначение:** локальный прогноз количества доставок на следующие 24 часа по журналам в DOCX.

### B. Project Overview

Streamlit-приложение читает журнал доставок из DOCX-файлов, нормализует записи, строит HIST/CURRENT-признаки, ищет аномалии и выдаёт прогноз с объяснением. Работает полностью локально на `127.0.0.1`, без внешних API и облачных БД. В репозитории также лежат EDA-ноутбуки и эксперименты с моделями.

### C. Architecture & Engineering

- **Parsing:** `python-docx`, извлечение таблиц, нормализация дат/адресов/категорий.
- **Features/models:** HIST и CURRENT-модели, scikit-learn, joblib; эксперименты в ноутбуках.
- **Analytics:** аномалии, новые адресаты, сдвиг категорий; объяснение прогноза.
- **UI:** Streamlit, локальный сервер, авто-выбор свободного порта.
- **Storage:** локальные файлы/PA-данные, pyarrow.
- **Tests:** 1 тест (`tests/test_pipeline.py`).

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | приложение | код |
| Streamlit | UI | локальный интерфейс | код |
| pandas / NumPy | Data | обработка данных | requirements |
| scikit-learn | ML | модели прогноза | requirements |
| python-docx | Parsing | чтение DOCX | requirements |
| Matplotlib | Visualization | графики | requirements |
| PyArrow / joblib | Data/ML | кэш и модели | requirements |

**Additional:** pytest. Jupyter-ноутбуки — исследовательский слой.

### E. Key Engineering Contributions

- Парсинг и нормализация неоднородных DOCX-журналов.
- Feature engineering для HIST/CURRENT-прогноза.
- Детекция аномалий и объяснение результата.
- Локальный Streamlit-интерфейс без внешних зависимостей.

### F. Results

- Работающий локальный инструмент прогноза и набор EDA/модельных ноутбуков.
- Точность прогноза не подтверждена.

### G. Resume-Ready Description

**Local Delivery Volume Forecasting Tool**

Role: Author / Data Scientist (to be confirmed)
Period: Sep 2026

**Overview:** Local Streamlit application forecasting next-day delivery volume from DOCX delivery logs.

**Key Contributions:**
- Built DOCX ingestion and normalization for heterogeneous delivery journals.
- Engineered historical/current features and trained forecasting models with scikit-learn.
- Added anomaly detection and human-readable forecast explanations.
- Delivered a fully local UI with no external APIs.

**Technology Stack:** Python, Streamlit, pandas, NumPy, scikit-learn, python-docx, Matplotlib, PyArrow.

---

## 13. Gurnalu Secure Storage

### A. Основная информация

- **Project Name:** Gurnalu
- **Suggested NDA-safe Name:** Secure Hierarchical Document Storage
- **Project Type:** Personal / Internal (требует подтверждения)
- **Period:** 2026-09-11 — 2026-09-13 (файлы; git отсутствует)
- **My Role:** требует подтверждения
- **Назначение:** self-hosted хранилище служебной документации с иерархическим RBAC, версионированием и шифрованием.

### B. Project Overview

Веб-хранилище документов: пользователи, группы, подразделения и уровни доступа; загрузка/скачивание файлов, версии, audit log и обязательный WebAuthn/passkey-фактор. Метаданные — SQLite, файлы — локальное шифрованное хранилище. Транспорт — Nginx + TLS 1.3, развёртывание через Docker Compose.

### C. Architecture & Engineering

- **Backend:** FastAPI, SQLAlchemy, SQLite, pydantic-settings; сервисы auth, files, WebAuthn, backup, seed.
- **Security:** AES-256-GCM для файлов at rest, WebAuthn assertion verification (CBOR/COSE, ES256/ES384/ES512/RS256/EdDSA), replay protection, CSRF/Origin checks, rate limit, security headers, HttpOnly/SameSite cookies.
- **RBAC:** группы → подразделения + permissions, audit log.
- **Frontend:** React 18 + TypeScript + Ant Design + `@simplewebauthn/browser`; Vite.
- **Infra:** Docker Compose, Nginx TLS 1.3, self-signed script.
- **Tests:** 2 сценария (WebAuthn flow, HTTP WebAuthn).

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python / FastAPI | Backend | API | код |
| SQLite + SQLAlchemy | Database | метаданные | код |
| AES-256-GCM (cryptography) | Security | шифрование файлов | код |
| WebAuthn / CBOR/COSE | Security | passkey-аутентификация | код |
| React + TypeScript | Frontend | UI | package.json |
| Ant Design | Frontend | компоненты | package.json |
| Nginx + TLS 1.3 | Infrastructure | reverse proxy | nginx/ |
| Docker Compose | Infrastructure | deployment | compose |

**Additional:** pydantic, cbor2, python-multipart, Vite.

### E. Key Engineering Contributions

- Ручная реализация WebAuthn-верификации без внешних библиотек.
- Иерархическая RBAC-модель и audit log.
- Шифрование файлов at rest и безопасная работа с ключами.
- Rate limiting, CSRF и security headers.
- Docker/Nginx TLS-развёртывание.

### F. Results

- Реализован MVP хранилища с загрузкой, версиями, доступом и passkey-логином.
- Ограничения MVP: нет встроенных редакторов, антивируса, внешнего аудита.
- Production-нагрузка не подтверждена.

### G. Resume-Ready Description

**Secure Hierarchical Document Storage**

Role: Author / Backend & Security Engineer (to be confirmed)
Period: Sep 2026

**Overview:** Self-hosted document repository with hierarchical RBAC, encrypted storage, versioning, and passwordless authentication.

**Key Contributions:**
- Implemented WebAuthn/passkey verification manually (CBOR/COSE, multiple algorithms, replay protection).
- Designed hierarchical access control, audit logging, and file versioning.
- Added AES-256-GCM encryption at rest and hardened HTTP security (CSRF, rate limits, headers).
- Containerised the FastAPI/React stack behind Nginx with TLS 1.3.

**Technology Stack:** Python, FastAPI, SQLite, SQLAlchemy, WebAuthn, AES-256-GCM, React, TypeScript, Ant Design, Nginx, Docker.

---

## 14. static-moov (radio-intercepts v2)

### A. Основная информация

- **Project Name:** static-moov — radio-intercepts v2
- **Suggested NDA-safe Name:** Radio Intercept Analytics Pipeline
- **Project Type:** Research / Personal (требует подтверждения)
- **Period:** 2026-09-06 — 2026-09-07 (git; 6 коммитов)
- **My Role:** автор (указан в pyproject)
- **Назначение:** local-first движок анализа исторических транскрибированных радиоперехватов.

### B. Project Overview

Pipeline превращает сырые Excel-расшифровки в структурированный датасет: эпизоды, атрибуция говорящих, частотные и коммуникационные группы, событийный движок, «пьесы» (сценарные расшифровки), Euler-диаграммы и карту перемещений. Результат отдаётся через FastAPI и React-интерфейс. Проект сознательно не использует облачные LLM в runtime.

### C. Architecture & Engineering

- **Pipeline:** stage1–stage8: загрузка/дедупликация, очистка и разбиение на реплики, нормализация позывных, атрибуция говорящих (L0–L3), события, сборка сцен.
- **Analytics:** communication groups через Leiden/igraph, networkx-граф, frequency groups, plays, карта.
- **LLM:** локальный Ollama `qwen3:8b` для спорных атрибуций/событий; OpenAI-overlay помечен как legacy и удаляется (spec §45).
- **API/UI:** FastAPI на `127.0.0.1:8900`, React 19 + Vite + Tailwind + MapLibre.
- **Data:** JSON/JSONL-артефакты (`episodes.jsonl`, `communication_groups.json`, `callsign_registry.json` и др.).
- **Tests:** no-cloud invariant + инварианты позывных (2 файла).

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | pipeline/API | pyproject |
| networkx | Graph | граф связей | зависимости |
| igraph + leidenalg | Graph ML | communication groups | зависимости |
| FastAPI | Backend/API | локальный API | код |
| Ollama (qwen3:8b) | Local LLM | атрибуция/события | код |
| React + TypeScript | Frontend | визуализация | package.json |
| MapLibre GL | Mapping | карта перемещений | package.json |
| openpyxl | Data | чтение Excel | зависимости |

**Additional:** pandas-подобная обработка через стандартные структуры, Tailwind, Vite, pytest. `local-ml` extra (torch/transformers/sentence-transformers) — опционально, для Milestone 2+.

### E. Key Engineering Contributions

- Многостадийный pipeline обработки радиоперехватов с полной lineage.
- Нормализация позывных и многоуровневая атрибуция говорящих.
- Event engine и сборка сценариев/«пьес».
- Community detection для коммуникационных групп.
- FastAPI + картографический frontend.
- Инвариант «no cloud» и тесты на него.

### F. Results

- Реализован pipeline stage1–8 и аналитический API/UI.
- Артефакты `output_v2` присутствуют.
- Метрики качества атрибуции не подтверждены.

### G. Resume-Ready Description

**Radio Intercept Analytics Pipeline**

Role: Author / Data & Backend Engineer
Period: 2026

**Overview:** Local-first pipeline converting transcribed radio intercepts into structured episodes, speaker attributions, communication groups, events, and geospatial narratives.

**Key Contributions:**
- Built an 8-stage ETL pipeline with deduplication, text normalization, callsign handling, and full lineage.
- Implemented multi-level speaker attribution with rules and local LLM assistance.
- Added graph analytics (Leiden communities) and event/play generation.
- Developed a FastAPI analytics API and React/MapLibre visualization.
- Enforced a no-cloud runtime invariant with automated tests.

**Technology Stack:** Python, networkx, igraph/leidenalg, FastAPI, Ollama, React, TypeScript, MapLibre, openpyxl.

---

## 15. Radio Embedding Factory

### A. Основная информация

- **Project Name:** Radio Embedding Factory
- **Suggested NDA-safe Name:** Domain Embedding Dataset & Training Factory
- **Project Type:** Research / Personal (требует подтверждения)
- **Period:** 2026-09-07 (git, один коммит)
- **My Role:** автор (указан в pyproject)
- **Назначение:** подготовка датасета и review-workflow для русскоязычной conversational embedding-модели; Milestone 1 завершён, Milestone 2–6 (обучение, benchmark, evaluation) не начаты.

### B. Project Overview

«Project 1» в связке с `static-moov` («Project 2»): читает versioned canonical artifact из static-moov, строит contextual units, candidate pairs (positive/hard/easy), group-aware splits с leakage-отчётом (leakage pass=true), очередь human review и Gold Set. Отдаёт dataset report и samples через локальный FastAPI. Обучение и benchmark не реализованы (Milestone 2–6 находятся в статусе «не начато»). `torch`/`sentence-transformers` объявлены как optional-зависимости, но в текущей версии не используются.

### C. Architecture & Engineering

- **Input:** read-only чтение canonical contract (`output_v2` static-moov).
- **Dataset:** нормализация текста (9 правил), mining пар, лексиконы мата/сленга/отрицаний/ASR-искажений, splits с temporal holdout и leakage report.
- **Review:** очередь accept/reject/edit → Gold Set.
- **Reporting:** JSON/Markdown-статистика датасета, samples.
- **API:** FastAPI на `127.0.0.1:8901` с эндпоинтами health/report/samples/leakage/pairs/review/gold.
- **Training:** torch/transformers/sentence-transformers/scikit-learn объявлены как optional-зависимости (`train` extra); обучение в текущей версии не реализовано (Milestone 2–6 не начаты).
- **Tests:** 1 тест на границы проекта.

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | pipeline/API | pyproject |
| FastAPI | Backend/API | review/dataset API | код |
| pydantic/dataclasses | Data models | units/pairs | код |
| openpyxl | Data | доменный словарь | зависимости |
| sentence-transformers / torch | ML (optional) | fine-tuning | pyproject extra |
| scikit-learn | ML (optional) | оценка/сплиты | pyproject extra |
| pytest | Testing | boundary test | tests |

**Additional:** uvicorn, huggingface-hub, `uv` build. Основной runtime не требует ML-стека.

### E. Key Engineering Contributions

- Контракт данных между двумя проектами (read-only canonical artifact из static-moov).
- Детерминированный mining positive/hard/easy пар (57 793 units, 2 813 pairs).
- Group-aware split + temporal holdout + leakage-отчёт (leakage pass=true).
- Human-review workflow и Gold Set (review queue реализован; Gold Set не использовался).
- Dataset API и отчётность через локальный FastAPI.

### F. Results

- Milestone 1 завершён: canonical contract reader, 57 793 contextual units, 2 813 candidate pairs, group-aware splits, leakage audit (pass=true), review queue, dataset report, FastAPI.
- Milestone 2–6 (обучение, benchmark, Gold Set review, evaluation, model bundle) не начаты.
- Обучение и benchmark не реализованы; метрики отсутствуют.
- 5 590 сцен использовано в dataset pipeline из 5 739 canonical сцен.

### G. Resume-Ready Description

**Domain Embedding Dataset & Training Factory**

Role: Author / ML Data Engineer
Period: Sep 2026

**Overview:** Reproducible dataset and training factory for a Russian conversational embedding model over radio-intercept transcripts.

**Key Contributions:**
- Defined a read-only canonical data contract between analytics and ML projects.
- Implemented deterministic pair mining, hard-negative generation, and group-aware splits with leakage reporting.
- Built a human-review queue and Gold Set workflow.
- Exposed dataset statistics and review operations through a local FastAPI service.

**Technology Stack:** Python, FastAPI, pydantic, openpyxl, sentence-transformers, PyTorch, scikit-learn, pytest.

---

## 16. Radio Embedding Encoder (profanity_fuck)

### A. Основная информация

- **Project Name:** radio-embedding (profanity_fuck)
- **Suggested NDA-safe Name:** Russian Conversational Embedding Model
- **Project Type:** Research / Personal (требует подтверждения)
- **Period:** 2026-09-06 (файлы; git отсутствует)
- **My Role:** требует подтверждения
- **Назначение:** обучение и оценка локального embedding-энкодера для разговорного русского, сленга и ненормативной лексики.

### B. Project Overview

Исследовательский ML-проект: строит корпус и contextual units, генерирует пары и hard negatives, обучает sentence-embedding модель на базе `DeepPavlov/distilrubert-base-cased-conversational`, затем оценивает retrieval/similarity на benchmark с аудитом утечек. Есть эксперименты baseline / E1 / E4, dashboard и строгий local-only инвариант.

### C. Architecture & Engineering

- **Dataset:** parse, contextual units, pair generation, hard negatives, splits, gold candidates.
- **Training:** sentence-transformers, собственные losses/callbacks, конфиги экспериментов, checkpoints.
- **Evaluation:** retrieval, similarity, temporal, hard-negative, profanity-метрики; benchmark v2 с duplicate robustness и leakage audit.
- **Dashboard:** статический HTML + PNG.
- **Runtime:** локальный, без OpenAI/облачных API; `OPENAI_API_KEY` не требуется.
- **Experiments:** `baseline`, `exp_001_e1_w0`, `exp_002_e4_w0` с сохранёнными метриками.

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | ML pipeline | pyproject |
| sentence-transformers | ML | fine-tuning/embeddings | extra train |
| PyTorch | ML | обучение | extra train |
| transformers / Hugging Face | ML | модель/токенизатор | extra train |
| NumPy / SciPy | Math | метрики | зависимости |
| Matplotlib | Visualization | dashboard | зависимости |
| openpyxl | Data | исходные Excel | зависимости |

**Additional:** sentencepiece, huggingface-hub, pytest. `uv` для окружения.

### E. Key Engineering Contributions

- Построение доменного корпуса и пар для contrastive-обучения.
- Fine-tuning conversational Russian embedding-модели.
- Benchmark v2 с аудитом утечек и hard-negative анализом.
- Метрики retrieval/similarity и error analysis.
- Воспроизводимые эксперименты и dashboard.

### F. Results

- Три обученных эксперимента: baseline, exp_001 (E1), exp_002 (E4); checkpoints и метрики сохранены.
- **Benchmark v1** (устаревший, `metrics.obsolete.json`): Spearman 0.219 (baseline) → 0.439 (E1). Не использовать как актуальный результат.
- **Benchmark v2** (`metrics.json`): `reviewed=false`, semantic positives `n_pos=0` — human review не проводился, semantic-прирост не подтверждён. Метрики v2 отражают proxy-separation внутри same-episode/hard-negative пар.
- Benchmark запускался на другой машине (путь модели содержит `миллитар` кириллицей); воспроизведение на текущей HP не проверялось.

### G. Resume-Ready Description

**Russian Conversational Embedding Model**

Role: ML Engineer (to be confirmed)
Period: Sep 2026

**Overview:** Local embedding model for noisy Russian conversational speech, slang, and profanity, trained on radio-intercept transcripts.

**Key Contributions:**
- Built corpus construction, contextual unit extraction, pair generation, and hard-negative mining.
- Fine-tuned a conversational Russian transformer with sentence-transformers.
- Implemented a benchmark with leakage auditing, duplicate robustness, and retrieval metrics.
- Ran reproducible baseline and fine-tuning experiments with error analysis and dashboards.
- Enforced a fully local inference invariant.

**Technology Stack:** Python, PyTorch, sentence-transformers, Hugging Face Transformers, NumPy, SciPy, Matplotlib.

## 17 & 18. DevLink + Remote Access Control Center

> **Portfolio decision:** One portfolio entry — two separate technical implementations of the same idea (remote access to a local machine for AI coding agents). DevLink: Node.js / Express. Remote Access Control Center: Python / FastAPI. No shared code or cross-references between the two repositories.

---

## 17. DevLink

### A. Основная информация

- **Project Name:** DevLink
- **Suggested NDA-safe Name:** Mobile Remote Development Gateway
- **Project Type:** Personal / Internal tooling (требует подтверждения)
- **Period:** 2026-10-27 (даты файлов; git отсутствует)
- **My Role:** требует подтверждения
- **Назначение:** удалённая работа с локальными проектами и AI-агентами с телефона через браузер.

### B. Project Overview

Локальный Node.js-шлюз запускает сессии Claude Code / Codex против выбранного проекта и стримит ход работы в мобильный веб-интерфейс. Поддерживает выбор проекта, агента и модели, продолжение прошлой сессии, подтверждение опасных tool-call'ов и переподключение без потери turn'а. Наружу публикуется через Cloudflare Tunnel и защищён PIN-логином.

### C. Architecture & Engineering

- **Server:** Node.js, Express 5, HTTP/SSE; turn как отдельная сущность, буферизация и replay при reconnect; approvals для destructive/outward-facing действий.
- **Providers:** Claude через `@anthropic-ai/claude-agent-sdk`; Codex через `codex app-server` (JSON-RPC over stdio); нормализация сообщений в общий протокол.
- **Client/Web:** React 19 + TypeScript, mobile-first компонент; отдельный framework-neutral TS-клиент с SSE-парсером.
- **Security:** PIN → session token, allowlist команд, ограничение попыток, CORS.
- **Config:** `projects.json`, `config.json`, shell-скрипты запуска и туннеля.
- **Tests:** node:test для auth, permissions, providers, integration.

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Node.js | Runtime | gateway | package.json |
| Express 5 | Backend | HTTP API | код |
| SSE | Streaming | поток хода агента | код |
| React + TypeScript | Frontend | мобильный UI | package.json |
| Claude Agent SDK | AI integration | провайдер Claude | код |
| Codex app-server | AI integration | провайдер Codex | код |
| Cloudflare Tunnel | Networking | публикация | tunnel.sh |
| node:test | Testing | тесты | package.json |

**Additional:** REST, JSON-RPC, markdown rendering. `remote-dev` — предыдущая версия этого модуля; в портфеле оставлен только DevLink.

### E. Key Engineering Contributions

- Архитектура «turn отдельно от SSE-соединения» с replay после reconnect.
- Адаптеры двух разных агентских провайдеров под единый протокол.
- Механизм approvals для опасных tool-call'ов.
- PIN-auth и ограничения доступа.
- Мобильный web-клиент и переиспользуемый TS-клиент.
- Публикация через Cloudflare Tunnel.

### F. Results

- Реализован рабочий шлюз с двумя провайдерами, мобильным UI и тестами.
- Production-нагрузка и число пользователей не подтверждены.

### G. Resume-Ready Description

**Mobile Remote Development Gateway**

Role: Author (to be confirmed)
Period: Aug 2026 – Oct 2026

**Overview:** Mobile-first gateway for running and supervising local AI coding agents on remote projects.

**Key Contributions:**
- Built an Express/SSE gateway decoupling agent turns from client connections, with replay after reconnect.
- Integrated Claude Agent SDK and Codex app-server behind a unified provider protocol.
- Implemented approval flows for destructive or externally visible tool calls.
- Added PIN authentication, command allow-listing, and a React mobile client.
- Exposed the service securely through a Cloudflare Tunnel.

**Technology Stack:** Node.js, Express, SSE, React, TypeScript, Claude Agent SDK, Codex, Cloudflare Tunnel.

---

## 18. Remote Access Control Center

### A. Основная информация

- **Project Name:** Dev Control Center (remote_access)
- **Suggested NDA-safe Name:** AI Agent Control Center
- **Project Type:** Personal / Internal tooling (требует подтверждения)
- **Period:** 2026-08-09 — 2026-08-10 (даты файлов; git-репозиторий без коммитов)
- **My Role:** требует подтверждения
- **Назначение:** единый пульт для управления проектами и CLI-агентами разработки с телефона.

### B. Project Overview

FastAPI-сервис показывает список проектов, их git-состояние, запущенные AI-сессии и позволяет отправлять задания Claude Code/Codex. Отдельно от DevLink фокусируется на обзоре всех проектов, живых терминальных сессиях и мониторинге, а не на одном чате. Доступ — через Cloudflare Access; сервис слушает localhost и работает как systemd user unit.

### C. Architecture & Engineering

- **Backend:** FastAPI, Jinja/static PWA, SQLite для метаданных; REST API для projects/agents/git/files/sessions/events/approvals.
- **Agents:** адаптер Claude SDK, управление локальными сессиями; чтение `claude agents --json` и JSONL-истории, привязка к tmux/pty.
- **Git:** status/diff/branch/commit-информация с таймаутами и обрезкой больших diff.
- **Security:** Cloudflare Access JWT middleware, dev-bypass только явно, без публикации портов.
- **Files:** безопасный просмотр файлов проекта по allowlist расширений.
- **Infra:** systemd user service, Cloudflare Tunnel config, Docker Compose (опционально), shell-скрипты.
- **Frontend:** статический mobile-first PWA (HTML/CSS/JS).

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python / FastAPI | Backend | API и UI | код |
| SQLite | Database | метаданные | код |
| PyJWT | Security | Cloudflare Access JWT | requirements |
| Claude Agent SDK | AI integration | запуск агентов | requirements |
| tmux / pty | Process control | терминальные сессии | код |
| Git CLI | VCS integration | status/diff | код |
| Cloudflare Tunnel / Access | Networking | защищённый доступ | config |
| systemd | Operations | автозапуск | unit |

**Additional:** uvicorn, PyYAML, httpx, статический PWA, Docker Compose.

### E. Key Engineering Contributions

- Централизованный реестр проектов и их git-состояния.
- Интеграция с живыми CLI-сессиями Claude Code (процессы, tmux/pty, JSONL).
- API для агентов, approvals, событий и файлов.
- Защита через Cloudflare Access JWT.
- Mobile-first PWA и systemd-развёртывание.

### F. Results

- Реализован рабочий control center с API и PWA.
- Git-репозиторий не содержит коммитов — история изменений отсутствует.
- Метрики эксплуатации не подтверждены.

### G. Resume-Ready Description

**AI Agent Control Center**

Role: Author (to be confirmed)
Period: Aug 2026

**Overview:** Self-hosted control plane for monitoring projects and supervising local AI coding agents from a phone.

**Key Contributions:**
- Built FastAPI services for project registry, git state, files, agents, approvals, and events.
- Integrated live Claude Code sessions via process inspection, tmux/pty, and JSONL transcripts.
- Added Cloudflare Access JWT authentication and localhost-only exposure.
- Delivered a mobile-first PWA and systemd deployment.

**Technology Stack:** Python, FastAPI, SQLite, PyJWT, Claude Agent SDK, tmux, Git, Cloudflare Access, systemd.

---

## 19. RadarTerra (A2A/MCP)

### A. Основная информация

- **Project Name:** RadarTerra
- **Suggested NDA-safe Name:** Multi-Agent Real-Estate Intelligence Platform
- **Project Type:** Educational / Research stand (по README)
- **Period:** 2026-10-28 — 2026-10-31 (git)
- **My Role:** автор/участник; требует подтверждения
- **Назначение:** поиск, мониторинг и анализ рынка недвижимости через цепочку AI-агентов.

### B. Project Overview

Учебный, но работающий стенд: четыре основных агента (Query → Parser → Analyzer → Reporter) общаются по протоколу A2A, а инструменты вызывают через MCP. Дополнительно есть агенты проверки объявлений и market intelligence. Центрального оркестратора нет — каждый агент знает только соседа. Backend и Web UI позволяют вести диалог, хранить сессии и смотреть мониторинг.

### C. Architecture & Engineering

- **Agents:** `query_agent`, `parser_agent`, `analyzer_agent`, `reporter_agent`, `listing_verification_agent`, `market_intelligence_agent`; A2A JSON-RPC, Agent Card discovery, `context_id`.
- **MCP servers:** `realestate_mcp`, `comparables_mcp`, `telegram_mcp`; инструменты возвращают JSON.
- **LLM:** локальный Ollama (`qwen3:0.6b`) для извлечения критериев; fallback-режим.
- **Backend:** FastAPI, auth, users, chat, monitoring, admin; SQLite для сессий/пользователей/кэшей.
- **Analytics:** дедупликация, оценка стоимости, рыночные метрики, geography, source planning, validation.
- **Observability:** OpenTelemetry API/SDK/OTLP → Jaeger; телеметрия A2A/MCP.
- **Infra:** Docker Compose, healthchecks, deploy-скрипты, smoke tests.
- **Tests:** 82 test-файла.

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python | Language | backend/agents | код |
| A2A SDK | Agent protocol | межагентное общение | requirements |
| MCP SDK | Tool protocol | инструменты агентов | requirements |
| FastAPI | Backend/API | Web UI backend | код |
| Ollama (Qwen3) | Local LLM | извлечение критериев | compose/код |
| SQLite | Database | сессии, пользователи, кэш | код |
| OpenTelemetry | Observability | трассировка | requirements |
| Docker Compose | Infrastructure | запуск | compose |

**Additional:** httpx, BeautifulSoup, pydantic, pytest, Telegram MCP, Selenium (опционально, закомментирован).

### E. Key Engineering Contributions

- Реализация A2A-цепочки агентов без центрального оркестратора.
- MCP-серверы для недвижимости, сравнений и Telegram.
- Query Agent с локальной LLM и строгой схемой критериев.
- Backend/Web UI, сессии, auth, monitoring.
- Дедупликация и рыночная аналитика объявлений.
- OpenTelemetry-трассировка и Docker-развёртывание.

### F. Results

- Работающий учебный стенд с 6 агентами, MCP-инструментами и Web UI.
- 82 test-файла.
- Авторизация/PostgreSQL/Qdrant/Cloudflare Tunnel по README ещё не реализованы; текущее хранилище — SQLite.
- Production-метрики не подтверждены.

### G. Resume-Ready Description

**Multi-Agent Real-Estate Intelligence Platform (RadarTerra)**

Role: Author / AI Agent Engineer (to be confirmed)
Period: Oct 2026

**Overview:** Educational yet functional platform where specialized agents collaborate over A2A and invoke tools through MCP to search and analyse real-estate listings.

**Key Contributions:**
- Implemented a four-stage agent chain (query, parser, analyzer, reporter) without a central orchestrator.
- Built MCP servers for listings, comparables, and Telegram delivery.
- Added a local-LLM query agent with schema-constrained criteria extraction.
- Developed FastAPI backend, session persistence, auth, and monitoring.
- Instrumented A2A/MCP calls with OpenTelemetry and containerised the stack.

**Technology Stack:** Python, A2A SDK, MCP SDK, FastAPI, Ollama, SQLite, OpenTelemetry, Docker.

---

## 20. Zemelny (Next.js)

> **Portfolio decision:** Not a standalone portfolio entry. Frontend demo with static data only — no backend, no real API, no production usage. Retained here for completeness.

### A. Основная информация

- **Project Name:** Zemelny
- **Suggested NDA-safe Name:** Real-Estate Listings Frontend
- **Project Type:** Personal / Demo (требует подтверждения)
- **Period:** 2026-08-17 (файлы; git отсутствует)
- **My Role:** требует подтверждения
- **Назначение:** демонстрационный сайт объявлений о продаже земли, домов, квартир и коммерческой недвижимости.

### B. Project Overview

Next.js-приложение с главной страницей, каталогом, карточками объектов, фильтрами, избранным и переключением языка. Данные и изображения — локальные/захардкоженные; backend, база данных и реальные интеграции отсутствуют. Это frontend-макет, а не полноценная платформа.

### C. Architecture & Engineering

- **Framework:** Next.js 14 App Router, React 18, TypeScript.
- **UI:** Tailwind CSS, shadcn/ui-компоненты (button, card, input, select, badge), lucide-react.
- **Pages:** `/`, `/listings`, `/listings/[id]`, `/favorites`, `not-found`.
- **State:** избранное на клиенте/localStorage; i18n-контекст.
- **Data:** `lib/data.ts` со статическими объектами; внешних API нет.
- **Infra:** отсутствует; только `next dev/build/start`.

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Next.js 14 | Frontend | App Router | package.json |
| React 18 | Frontend | UI | package.json |
| TypeScript | Language | типизация | package.json |
| Tailwind CSS | Styling | стили | package.json |
| shadcn/ui + Radix | UI | компоненты | components/ui |
| lucide-react | UI | иконки | package.json |

**Additional:** class-variance-authority, clsx, tailwind-merge, tailwindcss-animate. Backend/БД/API отсутствуют.

### E. Key Engineering Contributions

- Вёрстка адаптивного каталога недвижимости.
- Фильтры, карточки, страница объекта, избранное.
- Локализация интерфейса.
- Компонентная структура на shadcn/ui.

### F. Results

- Реализован frontend-демо-сайт со статическими данными.
- Реальной загрузки объявлений, поиска и backend нет.

### G. Resume-Ready Description

**Real-Estate Listings Frontend**

Role: Frontend Developer (to be confirmed)
Period: Aug 2026

**Overview:** Responsive Next.js demo site for browsing land, house, apartment, and commercial property listings.

**Key Contributions:**
- Built listing catalogue, detail pages, filters, favourites, and language switching.
- Created a reusable shadcn/ui component layer with Tailwind.
- Implemented client-side favourites persistence and localized UI.
- Delivered a static-data demo without backend dependencies.

**Technology Stack:** Next.js, React, TypeScript, Tailwind CSS, shadcn/ui, lucide-react.

---

## 21. ErikFreight / Eric_logistik

### A. Основная информация

- **Project Name:** ErikFreight
- **Suggested NDA-safe Name:** AI Operations Assistant for Trucking
- **Project Type:** Contract / POC (требует подтверждения)
- **Period:** 2026-10-30 — 2026-10-31 (файлы; git без коммитов)
- **My Role:** требует подтверждения
- **Назначение:** AI-ассистент операций для американской грузовой логистики: Sales и Fleet модули.

### B. Project Overview

POC с двумя бизнес-модулями на одном FastAPI backend: AI Sales Assistant (обработка звонков/транскриптов, извлечение данных, preview записи в CRM) и Fleet (read/acknowledge API). Реализован MVP vertical slice в demo-режиме: детерминированный LLM-провайдер, dry-run, execution traces и идемпотентный replay.

### C. Architecture & Engineering

- **Backend:** FastAPI, PostgreSQL, SQLAlchemy async, Alembic; модули sales/fleet/traces/dashboard.
- **LLM:** единый gateway с demo-провайдером; при наличии ключа — внешний provider; строгая Pydantic-валидация результата.
- **Integrations:** API-клиенты с retry/pagination/token refresh; HubSpot CRM write preview; Asterisk-план в docs (не реализован).
- **Safety:** `DRY_RUN=true`, запрет CRM-write, recording download и внешних уведомлений по умолчанию.
- **Tracing:** сквозные execution traces (load → LLM → validate → persist → preview → audit).
- **Frontend:** React 18 + TypeScript + Vite.
- **Infra:** Docker Compose (app + PostgreSQL), идемпотентный seed.
- **Tests:** 8 test-файлов.

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.12 | Language | backend | pyproject |
| FastAPI | Backend/API | REST | код |
| PostgreSQL | Database | хранение | compose |
| SQLAlchemy / Alembic | ORM/Migrations | модель и миграции | код |
| Pydantic | Validation | схемы LLM/API | код |
| React + TypeScript | Frontend | UI | package.json |
| Vite | Frontend build | сборка | package.json |
| Docker Compose | Infrastructure | запуск | compose |

**Additional:** httpx, respx, pytest, Ruff. Внешний LLM и CRM — только в режиме конфигурации; по умолчанию demo/dry-run.

### E. Key Engineering Contributions

- Модульная архитектура Sales/Fleet/Traces на одном backend.
- LLM gateway с demo-провайдером и строгой валидацией.
- Execution tracing и идемпотентный replay.
- Safety-флаги и audit.
- API-клиенты с retry/pagination/token refresh.
- Docker-развёртывание и seed.

### F. Results

- Реализован MVP vertical slice AI Sales Assistant в demo-режиме.
- Fleet AI и живые интеграции намеренно не включены.
- Production-метрики не подтверждены.

### G. Resume-Ready Description

**AI Operations Assistant for Trucking (ErikFreight)**

Role: AI / Backend Engineer (to be confirmed)
Period: Oct 2026

**Overview:** Proof-of-concept AI operations assistant for a US trucking business, covering sales-call processing with a read/acknowledge fleet exception API.

**Key Contributions:**
- Built a modular FastAPI backend with sales, fleet, and execution-trace domains.
- Implemented an LLM gateway with schema validation, deterministic demo mode, and CRM write previews.
- Added end-to-end tracing, idempotent replay, audit logging, and safety guardrails.
- Created vendor API clients with retry, pagination, and token refresh.
- Delivered a React UI and Docker Compose deployment.

**Technology Stack:** Python, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Pydantic, React, TypeScript, Docker.

---

## 22. Food Inventory Matching

> **Portfolio decision:** Excluded from portfolio. Retained here for reference only.

### A. Основная информация

- **Project Name:** food-inventory-task
- **Suggested NDA-safe Name:** Fuzzy–Semantic Product Matching for Inventory Records
- **Project Type:** Contract / Applied task (требует подтверждения)
- **Period:** 2026-07-26 (код; входные данные — май 2025)
- **My Role:** требует подтверждения
- **Назначение:** обработка «грязных» Excel-запасов и сопоставление продуктов с утверждённым перечнем.

### B. Project Overview

Консольная программа читает утверждённый перечень и три Excel-файла разных схем, извлекает название/количество/дату, нормализует данные и сопоставляет продукты с эталоном. Формирует две итоговые таблицы, audit trail и метрики качества; исходные файлы не изменяются (проверка SHA-256).

### C. Architecture & Engineering

- **Adapters:** отдельный адаптер под каждую схему роты.
- **Normalization:** количество/единицы, строгая валидация дат, нормализация текста.
- **Matching:** `BaseMatcher` → `HybridMatcher`: RapidFuzz + token coverage + context rules + опциональный semantic (`intfloat/multilingual-e5-small`); пороги confidence/margin.
- **Aggregation/export:** батчи и суммы, `results.xlsx` (2 листа), `processing_audit.csv`, `metrics.json`.
- **Evaluation:** precision/recall/F0.5, coverage, false acceptance, агрегатные ошибки.
- **Tests:** 7 файлов (unit + integration, включая проверку неизменности входов).
- **CLI:** `food-inventory`.

### D. Technology Stack

**Core**

| Технология | Категория | Назначение | Подтверждение |
|---|---|---|---|
| Python 3.11+ | Language | CLI | pyproject |
| pandas | Data | таблицы | зависимости |
| openpyxl | Excel | чтение/запись XLSX | зависимости |
| RapidFuzz | Matching | fuzzy-сопоставление | зависимости |
| NumPy | Math | расчёты | зависимости |
| Pydantic | Validation | модели | зависимости |
| PyYAML | Config | правила | зависимости |
| sentence-transformers (optional) | ML | semantic matching | extra |

**Additional:** pytest. LLM/Ollama сознательно не используются.

### E. Key Engineering Contributions

- Адаптеры под три разные схемы входных файлов.
- Гибридный fuzzy + semantic + rule-based matcher с объяснимыми порогами.
- Полный audit trail и воспроизводимые метрики.
- Защита исходных файлов от изменения.
- Экспорт итоговых таблиц и CLI.

### F. Results

- На текущем датасете (39 строк): full-row precision/recall/F0.5 = 1.0, product/count/date accuracy = 1.0, 26 accepted / 13 rejected, coverage 66.7%, false acceptance 0 (по `outputs/metrics.json`).
- Результат получен на небольшом наборе; переносимость на другие данные не подтверждена.
- Вклад семантического (embedding) компонента в F0.5 = 1.0 не подтверждён артефактами; решающий вклад — fuzzy + context rules. Semantic используется опционально.

### G. Resume-Ready Description

**Fuzzy–Semantic Product Matching for Inventory Records**

Role: Data/ML Engineer (to be confirmed)
Period: Jul 2026

**Overview:** CLI pipeline normalizing heterogeneous Excel inventory records and matching products against an approved catalogue.

**Key Contributions:**
- Built schema-specific adapters for three source formats with strict date and quantity parsing.
- Implemented a hybrid matcher combining RapidFuzz, token coverage, context rules, and optional multilingual embeddings.
- Added confidence/margin filtering, audit trail, aggregate exports, and quality metrics.
- Guaranteed input immutability via SHA-256 verification and covered the pipeline with unit/integration tests.

**Technology Stack:** Python, pandas, openpyxl, RapidFuzz, NumPy, Pydantic, sentence-transformers (optional), pytest.

---

# Сводный технологический профиль

Статусы: **К** — подтверждено исходным кодом; **И** — инфраструктурная конфигурация; **З** — только зависимость; **Д** — только документация.

| # | Технология | Категория | Проекты | Как использовалась | Статус |
|---|---|---|---|---|---|
| 1 | Python | Language | почти все | backend, ML, ETL, CLI | К |
| 2 | FastAPI | Backend/API | AEA, Recommendation (admin), RAG, Workspace, Gurnalu, static-moov, Embedding Factory, Remote Access, RadarTerra, SPEKTR, ErikFreight | REST/SSE API, сервисы | К |
| 3 | Django + DRF | Backend/API | JobPlace Analytic | доменное веб-приложение и API | К |
| 4 | Node.js + Express | Backend | DevLink | шлюз агентских сессий, SSE | К |
| 5 | React + TypeScript | Frontend | Pugach, static-moov, Gurnalu, DevLink, ErikFreight, Workspace (Next), Zemelny | SPA, карты, чат, PWA | К |
| 6 | Next.js | Frontend | Workspace Platform, Zemelny | App Router, SSR/CSR UI | К |
| 7 | LangGraph | AI orchestration | AEA, JobPlace Analytic | граф диалога/сценариев, checkpointing | К |
| 8 | OpenAI API (official) | LLM | AEA, AI Creative, Recommendation (эмбеддинги), RAG, News Analyzer | генерация, judge, embeddings | К |
| 8a | OpenAI-compatible / Cloudflare AI Gateway | LLM gateway | JobPlace (production gateway) | совместимый OpenAI-интерфейс через Cloudflare | К |
| 9 | Ollama (local LLM) | Local LLM | SPEKTR, Pugach, RadarTerra, static-moov, Workspace, JobPlace (fallback) | локальные модели, embeddings | К |
| 10 | Embeddings (OpenAI / sentence-transformers / fastembed) | ML | Recommendation, RAG, SPEKTR, JobPlace, static-moov, Factory, Encoder, Food Inventory (opt.) | семантический поиск, matching | К |
| 11 | PyTorch | ML | RAG, SPEKTR, Factory, Encoder (optional) | инференс и fine-tuning | К/З |
| 12 | Hugging Face Transformers | ML | RAG, SPEKTR, Factory, Encoder | модели и токенизаторы | К/З |
| 13 | Qdrant | Vector DB | RAG, JobPlace, Workspace, SPEKTR, Pugach | dense/sparse поиск, retrieval | К |
| 14 | PostgreSQL | Database | AEA, Recommendation, RAG, JobPlace, Workspace, SPEKTR, ErikFreight, AI Creative | основное хранилище | К |
| 15 | pgvector | DB extension | Recommendation, SPEKTR | векторные эмбеддинги | К |
| 16 | SQLite | Database | Gurnalu, Remote Access, RadarTerra | метаданные, сессии, кэш | К |
| 17 | RabbitMQ / Amazon MQ | Messaging | AEA, Recommendation | очереди запросов/ответов | К |
| 18 | AWS ECS/ECR/CloudWatch/Secrets Manager | Cloud | AEA, Recommendation, RAG | deployment, логи, секреты | И/К |
| 19 | Terraform | IaC | Recommendation | AWS-модули | И |
| 20 | Docker / Docker Compose | Infrastructure | почти все | сборка и локальный запуск | К/И |
| 21 | GitLab CI / Bitbucket Pipelines | CI/CD | JobPlace, Workspace, AEA, Recommendation, RAG | сборка/деплой | И |
| 22 | A2A + MCP | Agent protocols | RadarTerra | межагентное взаимодействие и tools | К |
| 23 | Claude Agent SDK / Codex app-server | Agent integration | DevLink, Remote Access | запуск и стриминг CLI-агентов | К |
| 24a | WebAuthn (CBOR/COSE) | Security | Gurnalu | passkey-аутентификация | К |
| 24b | AES-256-GCM | Security | Gurnalu | шифрование файлов at rest | К |
| 24c | Fernet (cryptography) | Security | Workspace | шифрование секретов тенантов | К |
| 25 | Playwright | Automation | AI Creative | скриншоты страниц | К |
| 26 | Tesseract OCR | CV/OCR | AI Creative | извлечение текста изображений | К |
| 27 | Telethon | Integration | JobPlace, AI Creative (AdBot), SPEKTR | Telegram-источники | К |
| 28 | OpenTelemetry | Observability | RadarTerra | трассировка A2A/MCP | К |
| 29 | GIS: MapLibre, GDAL, rasterio, geopandas, H3 | Geospatial | MapLibre — Pugach, static-moov; GDAL/rasterio/geopandas/H3 — Pugach | интерактивные карты, компиляция карт миссии | К |
| 30 | Unity 6 + C# | Game/Simulation | Future War Simulator | 3D-сцена (ранняя стадия) | К |

**Также использовались, но не вошли в top-30:** Streamlit (EDA, diagnostics), pandas/NumPy/SciPy (JobPlace, EDA, Recommendation, Encoder), scikit-learn (EDA, Factory, Encoder), Cloudflare Tunnel (Pugach, DevLink, Workspace, JobPlace, SPEKTR), Nginx/TLS (Gurnalu), WebSocket/SSE (Workspace, AEA, DevLink), pytest, Pydantic, SQLAlchemy/Alembic, BeautifulSoup/lxml, GDELT/MediaCloud, PyJWT, boto3.

## Наблюдения по профилю (без выводов о стаже)

- **LLM/RAG/agents:** LangGraph, RAG (hybrid retrieval + rerank), LLM-as-a-Judge, локальные Ollama-модели, A2A/MCP, агентские CLI-инструменты.
- **ML/NLP:** fine-tuning sentence embeddings, hard negatives, benchmark/leakage audit, кластеризация, Bayesian forecasting, hybrid fuzzy-semantic matching.
- **Backend/platform:** FastAPI/Django, multi-tenancy, очереди, SSE/WebSocket, JWT/OAuth, WebAuthn, PostgreSQL/Qdrant/pgvector.
- **Cloud/DevOps:** Docker, AWS ECS, Terraform, CI/CD, Cloudflare Tunnel.
- **CV/OCR:** ограниченно — Playwright + Tesseract + vision-модель в AI Creative; отдельного CV-проекта нет.
- **Frontend:** React/TypeScript/Next.js присутствует, но в основном как supporting skill, не как основной профиль.

---

# Вопросы кандидату

Ответы нужны, чтобы отделить подтверждённое от предположений и корректно собрать специализированные резюме.

## Роли и авторство

1. `Nik`, `Mykola Andrushok`, `Николай Андрушок` — это один и тот же git-аккаунт/человек? Можно ли объединять коммиты?
2. В AI Event Assistant README вы указаны как Assignee. Вы проектировали архитектуру, реализовывали код, или обе роли? Какие модули ваши?
3. В Recommendation Service у вас 31 коммит из ~160. Какие компоненты вы реализовали лично: online recommender, consumer, feature store, Conductor, инфраструктуру?
4. В RAG Service у вас 34 коммита. Вы делали generation pipeline, retrieval, ingestion или всё вместе? Кто был lead?
5. JobPlace Analytic и Workspace Platform — вы единственный разработчик или были другие участники? Кто принимал архитектурные решения?
6. В Mooving Pugach, static-moov, Radio Embedding Factory, Encoder — подтверждаете, что вы автор/основной разработчик?
7. RadarTerra — это учебный проект (курс/самообучение) или рабочая задача? Какова ваша роль?
8. ErikFreight и Food Inventory — это контрактные/заказные проекты, тестовые задания или личные эксперименты?

## Периоды и статус

9. Для проектов без git (AI Creative, profanity_fuck, EDA, Gurnalu, news_analizer, DevLink, Remote Access, ErikFreight, Zemelny) подтвердите реальные периоды работы, а не даты файлов.
10. AI Event Assistant: Stage 3 действительно не реализован? В коде есть `orchestrator/classify.py`, `entities.py` и др. — что из этого работает?
11. RAG Service: это production-сервис, внутренний пилот или PoC? Какие caller'ы реально использовали?
12. JobPlace Analytic: публичный продукт с пользователями или pet-project? Работает ли `jobplace.com.ua` в production?
13. Workspace Platform: были ли реальные клиенты/тенанты или это демо? Используется ли в production?
14. SPEKTR: для кого строился прогнозный пайплайн? Есть ли заказчик/заинтересованная сторона?
15. Future War Simulator: это только PoC окружения (что видно по коду) или позже появилась симуляция? Связан ли `militar/дельта` с этим репозиторием?
16. Military-проекты (Pugach, env_war, static-moov, EDA, food-inventory): можно ли их публично упоминать, или нужны NDA-safe формулировки/исключение?

## Вклад и глубина

17. Где вы реально писали Terraform/AWS-инфраструктуру, а где только использовали готовую? Это важно для Cloud/Platform CV.
18. Насколько глубоко вы работали с LangGraph: проектировали state/графы или поддерживали существующие?
19. WebAuthn в Gurnalu — полностью ваша реализация CBOR/COSE-верификации? Есть ли внешний security-review?
20. Unity/C#: какой реальный объём работы, кроме настройки проекта и спецификаций?
21. CV/OCR: был ли отдельный опыт computer vision, кроме Playwright + Tesseract в AI Creative?
22. Какие технологии вы бы **не** стали указывать в резюме как уверенные (например, Terraform, Unity, Kubernetes, CV)?

## Результаты и масштаб

23. Есть ли подтверждённые метрики: число пользователей, объём данных, latency, стоимость LLM, точность моделей, uptime?
24. Для Recommendation/RAG: какой трафик/нагрузка в production (RPS, число событий, размер корпуса)?
25. Для JobPlace: сколько вакансий/резюме/регионов, сколько пользователей, какие результаты внедрения?
26. Для radar/forecast-проектов: измерялось ли качество прогнозов? Можно ли публиковать цифры?
27. Для Food Inventory: датасет 39 строк — это реальные данные заказчика? Можно ли указывать метрику F0.5 = 1.0 с оговоркой о размере выборки?
28. Для Encoder: можно ли указывать улучшение Spearman 0.22 → 0.44, учитывая, что benchmark помечен как obsolete и не прошёл review?

## Публикация и NDA

29. Какие названия клиентов/продуктов можно раскрывать, а какие заменить NDA-safe формулировками?
30. Есть ли проекты, которые нужно полностью исключить из публичного CV (military, Telegram-инструменты, персональные данные)?
31. Для ExpoPlatform: можно ли указывать отрасль (event-tech) и стек, но не имя клиента?
32. Для JobPlace/Workspace: это ваши собственные продукты? Можно ли указывать бренд и домен?

---

# Ограничения анализа

- Анализ поверхностный: README, структура, манифесты, ключевые точки входа, git-метаданные. Функции и бизнес-логика построчно не проверялись.
- Приложение не запускалось, тесты не выполнялись; числа тестов взяты из структуры/README.
- Наличие зависимости не равно практическому использованию; в таблицах это разделено, где возможно.
- Секреты и `.env` не читались; в отчёте их нет.
- Даты без git — это даты файлов, а не подтверждённый период работы.
- Роль и личный вклад в командных проектах требуют ответов кандидата.

<!-- END OF REPORT -->
