# AI Engineering Interview Knowledge Base

**Автор:** Mykola  
**Версия:** 1.0  
**Дата создания:** 2026-11-28  
**Источники:** MASTER_PROJECT_PORTFOLIO.md v1.4, SPEKTR_PUGACH_OLLAMA_TECHNICAL_AUDIT.md, PROJECT_PORTFOLIO_REPORT_HP.md, PORTFOLIO_FINAL_TECHNICAL_REVIEW.md, source repos on HP  
**Назначение:** Каноническая инженерная база знаний для подготовки к техническим собеседованиям AI Engineer / ML Engineer / Applied AI Engineer.

---

## Changelog

| Версия | Дата | Изменения |
|---|---|---|
| 1.0 | 2026-11-28 | Первичная версия: 31 проект, 5 групп, Self-Hosted LLM Experience, Technical Interview Index |

---

## Статус-метки

- **CODE VERIFIED** — подтверждено чтением исходного кода на HP
- **CONFIG VERIFIED** — подтверждено чтением конфиг-файлов на HP
- **DOC VERIFIED** — подтверждено документацией (репозиторий на другом ноутбуке или только README/docs)
- **USER CONFIRMED** — подтверждено пользователем лично
- **INFERRED** — логически следует из контекста, без прямых подтверждений
- **NOT VERIFIED** — не проверено

> **Dell-проекты** (Groups 2 и 4): репозитории недоступны на HP; факты помечены DOC VERIFIED.  
> **HP-проекты** (Groups 1, 3, 5): репозитории доступны на HP; факты помечены CODE VERIFIED или CONFIG VERIFIED.

---

## Содержание / Technical Interview Index

| # | Проект | Группа | Приоритет | Ключевые темы |
|---|---|---|---|---|
| [1.1](#11-ai-event-assistant) | AI Event Assistant | Commercial (ExpoPlatform) | ⭐⭐⭐ | LangGraph, multi-tenant, SQL routing, grounding, AMQP, ECS |
| [1.2](#12-recommendation-service) | Recommendation Service | Commercial (ExpoPlatform) | ⭐⭐⭐ | ScoringEngine, FeatureStore, RabbitMQ, sigmoid/power/log |
| [1.3](#13-rag-service) | RAG Service | Commercial (ExpoPlatform) | ⭐⭐⭐ | HierarchicalChunker, BM42, CrossEncoder, Qwen3-Embedding-4B |
| [2.1](#21-court-transcript-classification) | Court Transcript Classification | Commercial (SoftTeco) | ⭐⭐ | Local LLM (Ollama), hybrid classification, LangGraph |
| [2.2](#22-insurance-rag-bot-poc) | Insurance RAG Bot | Commercial (SoftTeco) | ⭐ | FAISS, multilingual, Flask+LangChain |
| [2.3](#23-logistics-rag-bot-poc) | Logistics RAG Bot | Commercial (SoftTeco) | ⭐ | Google Drive sync, FAISS, re-index on demand |
| [2.4](#24-image-qc-toolkit) | Image QC Toolkit | Commercial (SoftTeco) | ⭐⭐ | Transfer learning, ResNet152/VGG16, alibi-detect, IsolationForest |
| [2.5](#25-hr-bot-on-spacy) | HR Bot on spaCy | Commercial (SoftTeco) | ⭐ | Custom NER training, NLP as intent classifier |
| [2.6](#26-tax-law-corpus-prep) | Tax-Law Corpus Prep | Commercial (SoftTeco) | — | Corpus engineering |
| [2.7](#27-partner-directory-scraper) | Partner Directory Scraper | Commercial (SoftTeco) | — | Scraping |
| [3.1](#31-mykola-ai) | MYKOLA AI | Personal AI Products | ⭐ | VAD, wake word, ONNX, state machine |
| [3.2](#32-ai-creative-evaluator) | AI Creative Evaluator | Personal AI Products | ⭐⭐ | LLM-as-a-Judge, structured output, 9-criterion scoring |
| [3.3](#33-jobplace-analytic) | JobPlace Analytic | Personal AI Products | ⭐⭐ | Multi-source ingestion, LangGraph, Bayesian forecasting |
| [3.4](#34-jobplace-workspace-platform) | JobPlace Workspace Platform | Personal AI Products | ⭐⭐ | Multi-tenant PostgreSQL isolation, provision_tenant(), Fernet |
| [3.5](#35-radarrerra) | RadarTerra | Personal AI Products | ⭐⭐ | A2A, MCP, OpenTelemetry, multi-agent |
| [3.6](#36-devlink--remote-access-control-center) | DevLink / Remote Access | Personal AI Products | ⭐ | Claude Agent SDK, SSE, Cloudflare |
| [3.7](#37-erikfreight) | ErikFreight | Personal AI Products | ⭐ | LLM extraction, demo mode, dry-run |
| [3.8](#38-crypto-chat-prototype) | Crypto-Chat | Personal AI Products | ⭐ | LLM text-to-GraphQL |
| [4.1](#41-telegram-corpus-analysis) | Telegram Corpus Analysis | Gov (Cyber Police) | ⭐ | NLP, spaCy/MITIE, vector similarity |
| [4.2](#42-prozorro-scraper) | Prozorro Scraper | Gov (Cyber Police) | ⭐ | Selenium, data collection |
| [4.3](#43-csv--elasticsearch) | CSV → Elasticsearch | Gov (Cyber Police) | — | Elasticsearch bulk |
| [4.4](#44-drone-research) | Drone Research | Gov (Cyber Police) | ⭐ | BiT embeddings, LSH, GPS tile stitching |
| [5.1](#51-spektr-news-forecasting) | SPEKTR News Forecasting | Militar | ⭐⭐⭐ | Ollama multi-model, VRAM management, clustering, forecasting |
| [5.2](#52-radio-embedding-factory) | Radio Embedding Factory | Militar | ⭐⭐ | Dataset factory, group-aware splits, leakage audit |
| [5.3](#53-delivery-eda--forecast) | Delivery EDA / Forecast | Militar | ⭐ | scikit-learn, Streamlit, DOCX parsing |
| [5.4](#54-static-moov) | static-moov | Militar | ⭐⭐ | 8-stage ETL, Leiden graph, local LLM attribution |
| [5.5](#55-news-analyzer-osint) | News Analyzer (OSINT) | Militar | ⭐ | LLM filtering, news ingestion |
| [5.6](#56-gurnalu-secure-storage) | Gurnalu Secure Storage | Militar | ⭐⭐ | WebAuthn/CBOR, AES-256-GCM, RBAC |
| [5.7](#57-mooving-pugach) | Mooving Pugach | Militar | ⭐⭐⭐ | Ollama embeddings, Qdrant, geospatial, DIS/MapForge |
| [5.8](#58-radio-embedding-encoder) | Radio Embedding Encoder | Militar | ⭐⭐ | Fine-tuning, hard negatives, benchmark design |
| [5.9](#59-future-war-simulator) | Future War Simulator | Militar | — | Unity 6/URP spec |

> **Приоритет ⭐⭐⭐** = наиболее вероятные темы на AI Engineer / ML Engineer интервью.  
> **Self-Hosted LLM** cross-cutting section: [перейти](#self-hosted-llm-engineering-experience).

---

---

# Self-Hosted LLM Engineering Experience

> **Критическая секция.** Не смешивать self-hosted Ollama (SPEKTR, Mooving Pugach, static-moov) с hosted OpenAI API.

## Обзор

| Проект | LLM | Тип использования | Evidence |
|---|---|---|---|
| SPEKTR | `qwen2.5:7b-instruct-q4_K_M` (fast) + `qwen2.5:14b` (heavy) + `qwen3.6:latest` (scheduled) | Генеративный, 10 задач | CODE VERIFIED |
| SPEKTR | `Qwen3-Embedding-0.6B` | Embedding (sentence-transformers, local path) | CODE VERIFIED |
| Mooving Pugach DIS | `qwen3-embedding:0.6b` | Embedding-only через Ollama `/v1/embeddings` | CODE VERIFIED |
| Mooving Pugach DIS | Ollama generative | Offline альтернатива (не default) | CODE VERIFIED |
| static-moov | `qwen3:8b` | Speaker attribution (спорные случаи) | CODE VERIFIED |
| Court Transcript | `qwen2.5:7b`, `smollm2:1.7b`, `nomic-embed-text` | Local-only классификация | DOC VERIFIED |
| RadarTerra | `qwen3:0.6b` | Multi-agent LLM | CODE VERIFIED |
| JobPlace Workspace | Ollama (один из провайдеров) | LLM provider fallback | CODE VERIFIED |

## SPEKTR: Детальная LLM-архитектура [CODE VERIFIED]

### Model inventory — эволюция

```
qwen2.5:32b (MVP, без GPU) → ~2-3 мин/запрос → отброшен
                   ↓
mistral:7b-instruct-q4_K_M → переход к qwen
                   ↓
qwen2.5:7b-instruct-q4_K_M  ← текущий FAST model (settings.ollama_model)
       + qwen2.5:14b          ← текущий HEAVY model (settings.ollama_merge_model)
       + qwen3.6:latest       ← scheduled (02:00 и 13:30 UTC)

Параллельно: multilingual-e5-large (1024-dim) → Qwen3-Embedding-0.6B (1024-dim, no schema change)
```

### Routing: какая модель для каких задач

| Задача | Модель | Формат ответа |
|---|---|---|
| Topic classification fallback | 7b (fast) | `{"relevant": bool, "topics": [...], "confidence": float}` |
| Relation type between clusters | 7b | `{"relation_type": str, "confidence": float, "reason": str}` |
| Cluster summary (daily) | 7b | свободный текст |
| Post-merge cluster dedup check | 14b (heavy) | `{"merge": bool, "reason": str}` |
| Scenario generation + critic | 14b default / qwen3.6 scheduled | `{"scenarios": [{type, text, claims}]}` |
| Forecast card justification | 14b | `{"justification": str}` |
| Forecast explainer | 7b | `{"explanation": str}` |
| Analytical report (markdown) | 14b | `{"markdown": str}` |
| Argument map conclusions | 7b | JSON nodes/edges |
| Retro graph LLM reranking | qwen3.6 (scheduled heavy) | `[{"cluster_id": ..., "score": ...}]` |

### Ollama systemd deployment

```ini
# /etc/systemd/system/ollama-custom.service
OLLAMA_HOST=0.0.0.0:5000       ← нестандартный порт (не 11434)
CUDA_VISIBLE_DEVICES=0,1
OLLAMA_KEEP_ALIVE=-1           ← модель всегда в VRAM
```

**GPU allocation:**
- GPU 0, 1 → Ollama LLM models
- GPU 2 → Embedding model (sentence-transformers, Qwen3-Embedding-0.6B)
- Нет конфликта VRAM между LLM и embedding

### Inference optimization patterns [CODE VERIFIED]

**1. Keyword-first с LLM fallback** (`src/topics/classifier.py:109-123`)
```
keyword_score() → match_count ≥ 2 → RELEVANT (нет LLM)
               → match_count = 1 → llm_classify() 7b, confidence ≥ 0.6 → RELEVANT
               → иначе → PROBABLY_RELEVANT
```
Экономия: большинство статей фильтруется без LLM-вызова.

**2. VRAM eviction — ensure_only()** (`src/llm/model_manager.py`)
```python
ensure_only(heavy_model):
    unload_all_except(model)  # POST /api/generate keep_alive=0
    poll GET /api/ps until absent  # 4 попытки × 2 сек
```
Проблема: 7b + 14b не помещаются в VRAM одновременно.

**3. keep_alive управление**
- `keep_alive="20m"` → держит модель между вызовами в batch
- `keep_alive=0` в `unload_model()` → немедленная выгрузка
- `OLLAMA_KEEP_ALIVE=-1` в systemd → постоянная резидентность fast-модели

**4. `asyncio.to_thread()`** для не-blocking inference
```python
await asyncio.to_thread(chat_json, model, messages, ...)
# Синхронный Ollama SDK → thread pool, event loop не блокируется
```

**5. `json_repair` fallback** (`src/llm/client.py:76-83`)
```python
_loads(): json.loads → JSONDecodeError → json_repair.repair_json()
```

**6. Retry с exponential backoff** (tenacity, 3 попытки, multiplier=0.4)

**7. `think=False`** для qwen3-series (`src/llm/client.py:63-66`)
Проблема: qwen3 emit `<think>...</think>` перед ответом → ломает strict JSON.

**8. Persistent LLM decision cache** (`src/llm/decision_cache.py`)
```
PostgreSQL llm_decision_cache → hash промпта → cached result
# Relation classifier проверяет cache перед вызовом LLM
```

**9. `format="json"` + fallback на другую модель**
```python
# В scenario engine:
for attempt_model in (gen_model, settings.ollama_model):  # 14b → 7b fallback
    result = chat_json(attempt_model, ...)
```

### Ollama API endpoints в SPEKTR

| Endpoint | Метод | Назначение |
|---|---|---|
| `/api/chat` | POST | Основной inference (через ollama Python SDK) |
| `/api/generate` | POST, `keep_alive=0` | Выгрузка модели из VRAM |
| `/api/ps` | GET | Список загруженных моделей (мониторинг VRAM) |

### Embedding: SPEKTR

**Текущая модель:** `Qwen3-Embedding-0.6B`
- Dim: 1024; Pooling: `lasttoken`; `normalize_embeddings=True`
- Загрузка: `SentenceTransformer(local_path, trust_remote_code=True)`
- Local path: переиспользуется из RAG Service другого проекта
- GPU: 2 (отдельно от Ollama)
- Prefix: `"passage: "` + `text[:512]`; Batch size: 64

**Clustering similarity formula:**
```
score = (cosine_embedding × 0.5) + (entity_jaccard × 0.3) + (topic_jaccard × 0.2)
```

**Temporal link scoring:**
```
w_embedding(0.35) + w_entity(0.25) + w_topic(0.15) + w_track(0.15) + w_transition(0.10)
```

**Qdrant collections:** `daily_clusters`, `argument_nodes` (cosine, 1024-dim)  
**pgvector:** хранение embeddings per-article + per-cluster; Python-side cosine (не SQL queries)

---

## Mooving Pugach: Детальная LLM-архитектура [CODE VERIFIED]

### Ключевое отличие от SPEKTR

| Аспект | SPEKTR | Pugach DIS |
|---|---|---|
| Generative LLM | 2 Ollama (7b+14b) + scheduled qwen3.6 | Default = hosted OpenAI; Ollama = offline alternative |
| Embedding | sentence-transformers, local GPU | Ollama HTTP endpoint `/v1/embeddings` |
| HTTP client | Python SDK `ollama>=0.4` | stdlib `urllib` (zero runtime deps) |
| GPU | 3 GPU (0,1 Ollama, 2 embedding) | Нет GPU для embedding (CPU Ollama) |
| Architecture | Monolith с модулями | Независимые микросервисы (DIS, MapForge, HSIS, OIS) |

### DIS embedding: Ollama HTTP (stdlib urllib)

```python
# services/doctrine/adapters/retrieval/embedder.py:21-24
# Нет SDK, нет httpx, нет requests — только urllib
url = f"{base_url}/embeddings"  # → http://host.docker.internal:11434/v1/embeddings
# batch_size = 32
# timeout = 600 сек (CPU: ~1 пассаж/сек)
# retry: 3 попытки, backoff [2, 8] сек, retryable = {429, 500, 502, 503, 504}
```

**Доступ из Docker:** `extra_hosts: host.docker.internal:host-gateway` → `DOCTRINE_EMBED_BASE_URL=http://host.docker.internal:11434/v1`

### DIS generative Ollama (offline alternative) [CODE VERIFIED]

```python
# services/doctrine/adapters/extraction/ollama_extractor.py:95-113
{
    "model": self.model,
    "prompt": build_prompt(fragment),
    "stream": False,
    "format": "json",
    "think": False,       # qwen3-series!
    "options": {
        "temperature": 0.0,
        "num_ctx": 6144,  # явно: Ollama default 4096 вызывал silent truncation
    }
}
# endpoint: POST /api/generate  (нативный Ollama, не OpenAI-compatible)
# timeout = 1800 сек (8B-модель на CPU = 826 сек/фрагмент при 11→1.2 t/s)
```

**Default provider в DIS:** `adapters/extraction/__init__.py:DEFAULT_PROVIDER="openai"` — hosted OpenAI  
**Offline use case:** корпуса, которые нельзя отправлять в облако

### Model mismatch detection (Qdrant point ID=0)

```
qdrant_index.py: MODEL_POINT_ID = 0
# При создании коллекции: insert point ID=0 с payload {"model": model_name}
# При поиске: читается model → лог mismatch → уничтожение и пересоздание коллекции
```

### File fallback index

```
EmbeddingIndex: JSONL файл
  header: {"count": N, "model": "qwen3-embedding:0.6b"}
  строки: {"chunk_id": ..., "source_id": ..., "text": ..., "vector": [...]}
  
При поиске: in-memory cosine similarity
MIN_SIMILARITY = 0.25 (ниже — не возвращается)
Используется когда QDRANT_URL не задан
```

---

## Ключевые вопросы интервью: Self-Hosted LLM

**Q: Как вы управляли VRAM при двух моделях в SPEKTR?**  
> `model_manager.py:ensure_only()` → polling `GET /api/ps` → `POST /api/generate keep_alive=0` на лишние модели. 4 попытки × 2 сек. Вызывается перед каждым scheduled heavy-analysis. Контроль: только одна модель в VRAM одновременно.

**Q: Почему SPEKTR использует нестандартный порт 5000?**  
> `ollama-custom.service` с `OLLAMA_HOST=0.0.0.0:5000` — вероятно, для co-существования с другим Ollama-инстансом или изоляции. `config/settings.py:70` подтверждает `ollama_host = "127.0.0.1:5000"`.

**Q: Как Pugach DIS достигает Ollama из Docker?**  
> `extra_hosts: host.docker.internal:host-gateway` в docker-compose. `DOCTRINE_EMBED_BASE_URL=http://host.docker.internal:11434/v1`.

**Q: Почему stdlib urllib вместо SDK в Pugach?**  
> Zero runtime dependencies — `requirements.txt` содержит только pydantic, fastapi, uvicorn. Три endpoint суммарно не требуют HTTP-клиента.

**Q: Как SPEKTR предотвращал silent JSON truncation от qwen3?**  
> `think=False` убирает `<think>...</think>` блоки. `json_repair` восстанавливает malformed JSON (trailing commas, unbalanced brackets). Fallback на 7b если 14b возвращает JSON-ошибку.

**Q: Как устроена эволюция embedding-модели в SPEKTR без schema migration?**  
> `intfloat/multilingual-e5-large` → `Qwen3-Embedding-0.6B` — обе 1024-dim. No schema change. `scripts/reembed_all.py` для одноразового re-embed существующих items (commit `d2e3db0`).

**Q: Как Pugach предотвращал деградацию при смене embedding-модели?**  
> Имя модели записывается в Qdrant (point ID=0 payload). При мismatch — уничтожение и пересоздание коллекции, не тихое ухудшение качества.

**Q: Как устроен keep_alive в Ollama?**  
> Три уровня: `"20m"` в `chat_json()` — держит модель между вызовами в batch. `0` в `unload_model()` — немедленная выгрузка. `-1` в systemd `OLLAMA_KEEP_ALIVE` — постоянная резидентность (fast-модель).

---

---

# Группа 1: Commercial Experience — ExpoPlatform

> Три сервиса. Единственный AI Engineer — полная ответственность за AI/ML-архитектуру всех трёх. CODE VERIFIED (репозитории на HP).

---

## 1.1 AI Event Assistant

**Период:** апрель–сентябрь 2026 | **Деплой:** AWS ECS Fargate (dev + production) [USER CONFIRMED]  
**Роль:** единственный AI Engineer ExpoPlatform

### Архитектура [CODE VERIFIED]

```
Client → FastAPI (SSE) → OAuth tenant resolution
         ↓
         Per-tenant connection pool (single-flight, LRU, idle expiry)
         ↓
         LangGraph StateGraph (AsyncPostgresSaver checkpoint)
           nodes: classify → route → tool_call → format
           conditional edges
         ↓
         SQL module (parameterized, scoped by event_id + allowed_ids)
         ↓                        ↓
         Grounding check    AMQP RPC → Recommendation Service
```

### Ключевые факты

- **LangGraph:** 4 ноды, `AsyncPostgresSaver`, state: `{last_turn, pending, thread_id}`
- **LLM:** GPT-4o-mini через `langchain-openai`; structured output для intent (6 классов) + entity (9 типов)
- **SQL safety:** LLM извлекает параметры → код строит parameterized queries. LLM никогда не видит ID, только семантику.
- **Grounding:** literal containment check — значения должны буквально содержаться в данных из БД. Работает именно потому, что значения отрендерены детерминированно.
- **Multi-tenant:** per-database connection pools, single-flight lock при инициализации, LRU + idle expiry
- **AMQP:** `reply_to` + `correlation_id` → future pattern, TLS SNI (pre-resolve IP ломает сертификат — зафиксировано)
- **SSE:** `turn_id` + asyncio lock → идемпотентность при concurrent turns
- **Tests:** 39 test-файлов, 704 test-функции; 928 test-cases в `doc/EP-42404_STATUS.md`
- **Terraform:** отсутствует (только в Recommendation Service)

### Tech Stack

Python 3.12, FastAPI, LangGraph, PostgreSQL, OpenAI GPT-4o-mini, RabbitMQ/Amazon MQ, AWS ECS Fargate, ECR, ALB, CloudWatch, Secrets Manager, Bitbucket Pipelines, asyncpg, aio-pika, langchain-openai, pydantic, httpx, boto3

### Вопросы интервью

**Q: Почему grounding как literal containment, а не семантическая проверка?**  
> Потому что значения отрендерены детерминированным кодом из БД — LLM не генерировал их. Если значение в ответе содержится в исходных данных буквально, это гарантирует отсутствие LLM-галлюцинации. Семантическая близость проверяла бы не источник, а смысл.

**Q: Как устроена изоляция тенантов?**  
> Per-tenant PostgreSQL database pools (не схемы, а БД). OAuth-токен → tenant ID → пул для этого тенанта. Схема интроспектируется при инициализации и кэшируется.

**Q: Как сериализуются concurrent SSE turns?**  
> `turn_id` + asyncio lock. При параллельных запросах с одним `thread_id` — сериализация через lock. `turn_id` обеспечивает идемпотентность при reconnect.

**Q: LangGraph vs простой if-else routing?**  
> StateGraph даёт checkpointing (AsyncPostgresSaver), resume после failures, turn-by-turn state management. Conditional edges делают routing явным и тестируемым. Простой if-else не дает персистентного state.

---

## 1.2 Recommendation Service

**Период:** июль 2025 – август 2026 | **Production-трафик** [USER CONFIRMED] | Update ~30s, serving 0.3–2s  
**Роль:** единственный AI Engineer ExpoPlatform

### ScoringEngine [CODE VERIFIED: `scoring_engine.py`]

```
ScoringEngine(params: dict, distance_matrix: {(cat1, cat2): float})

_calculate_single(user_cats, candidate_cats):
  → per user-cat: лучший match по distance_matrix
  → apply_distance_sensitivity(): 1/(1+distance×sensitivity) | binary threshold
  → apply_exact_match_bonus(): multiply by (1+bonus) if distance=0
  → effective_scores[] → aggregate_scores() → apply_precision_penalty() → scale()

calculate_batch(): vectorized via pandas apply
```

**ScoringParams** (хранятся как JSONB в PostgreSQL, per-event, изменяются без деплоя):
- `distance_sensitivity` — крутизна функции дистанции
- `exact_match_bonus` — бонус за точное совпадение
- `coverage_weight` — доля категорий с матчем
- `precision_penalty` — штраф за лишние категории кандидата
- `aggregation_method` — `weighted_mean` / `mean` / `max`
- `distance_threshold` — порог для binary threshold
- `score_scale` — `sigmoid` / `power` / `logarithmic`

**Три метода масштабирования (все → [0, 1]):**
- `sigmoid`: мягкая S-кривая (default для ровного ранжирования)
- `power`: `normalized ^ exponent` (подчёркивает различия)
- `logarithmic`: сжатие outliers

**Aggregation weights:** экспоненциальное затухание `[1.0, w, w², w³, ...]` — первые категории важнее

### FeatureStoreManager [CODE VERIFIED: `feature_store.py`]

```
FeatureStoreManager
  cache: {(tenant_name, event_id): EventFeatureStore}
  per-event locks + global lock  ← thread-safe
  background cleanup thread  ← memory eviction

EventFeatureStore.load():
  users, exhibitors, visitors, sponsors, news, sessions,
  groups, products, category_distances, bm_filters,
  scoring_params, incremental sync via data_sync_state
```

### RecommenderService.recommend() — 5 шагов

1. feature store → данные события (кэш)
2. user data → профиль
3. рекомендации per entity type
4. merge + rank (ScoringEngine.calculate_batch())
5. response (несколько entity-типов)

### Вопросы интервью

**Q: Как thread-safe доступ к feature store при concurrent RabbitMQ worker?**  
> per-event lock + global lock. При загрузке события: global lock на создание + per-event lock на мутацию. При чтении: только per-event shared lock. Background thread evict-ирует завершённые события.

**Q: Почему ScoringParams как JSONB, а не типизированные колонки?**  
> Параметры scoring специфичны для каждого события. Добавить новый параметр = не нужен ALTER TABLE + migrate. Настройка тюнинга непосредственно перед мероприятием без релиз-цикла.

**Q: Зачем exponential decay weights?**  
> Первые категории пользователя обычно наиболее точно отражают интерес (явно указанные). Хвостовые могут быть менее надёжными. Экспоненциальное затухание отдаёт приоритет первым без бинарного отсечения.

**Q: Как устроена категорийная distance matrix?**  
> `{(cat1, cat2): float}` upper-triangle, симметричный lookup O(1). `get_distance(a, b) = distance_matrix.get((min(a,b), max(a,b)), default)`. Строится один раз при загрузке события в FeatureStore.

**Tech Stack:** Python 3.12, RabbitMQ/Amazon MQ, PostgreSQL + pgvector, FastAPI, AWS ECS Fargate, Terraform, OpenAI embeddings, Pandas/NumPy, SQLAlchemy/SQLModel, DuckDB, Prometheus, Streamlit, testcontainers

---

## 1.3 RAG Service

**Период:** февраль–август 2026 | **Три независимых сервиса:** ingestion, retrieval, generation  
**Роль:** единственный AI Engineer ExpoPlatform

### Embedding Model [CONFIG VERIFIED]

**Активная:** `Qwen3-Embedding-4B`
- Dim: **2560**
- `SentenceTransformer(model_path, trust_remote_code=True, cache_folder=models_dir)`
- `normalize_embeddings=True`

**Sparse:** `SparseTextEmbedding("Qdrant/bm42-all-minilm-l6-v2-attentions")` через fastembed  
Результат: `chunk['vector']` (dense) + `chunk['sparse_vector'] = {indices, values}`

**9 моделей в config:** bge-large(1024), Qwen3-0.6B(1024), Qwen3-4B(2560), Qwen3-8B(4096), bge-m3(1024), bge-base(768), e5-base(768), bge-small(512), e5-small(384)

### Hierarchical Chunking [CODE VERIFIED: `hierarchical_chunker.py`]

3 стратегии по `page_type`:
- `navigation`: один parent-chunk с anchor-текстами ссылок
- `small` (<100 токенов): parent + optional child
- `large`: split по h2/h3 → `_create_child_chunks()` → `_merge_small_chunks()` (объединяет если combined ≤ 150 токенов)

Chunk fields: id, page_id, version, level (parent/child), parent_id, chunk_type, text, `text_for_embedding`, breadcrumbs, section_path, url, internal_only, confluence_section_id

### Hybrid Search [CODE VERIFIED: `searcher.py`]

```
HybridSearcher.search():
  embed query (precomputed, shared для primary + N additional)
  → _build_filter(): is_deleted=False, is_current=True, internal_only conditions, allowed_root_pages
  → _dense_search() ‖ _sparse_search()   ← Qdrant NamedVector + NamedSparseVector
  → _merge_results(): dedup by id (best score) → sort
  → _deduplicate_parent_child(): если child + parent оба в results — удаляет с меньшим score
```

**Params:** `top_k_dense=20`, `top_k_sparse=20`, `score_threshold=0.4`

### Cross-Encoder Reranking [CODE VERIFIED: `reranker.py`]

```python
CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
rerank(): pairs [query, text] → model.predict() → torch.sigmoid() → sort → top_k
rerank_split(): раздельно для primary и secondary collections
```

**Почему sigmoid:** нормализует raw CrossEncoder логиты в [0, 1] для сравнения.  
**rerank_split:** сохраняет баланс между разными knowledge domains.

### Query Analyzer [CODE VERIFIED: `query_analyzer.py`]

```
NLI: cross-encoder/nli-MiniLM2-L6-H768
Hypothesis: "This question asks about past or historical behavior."
score ≥ 0.7 → True (historical)
score < 0.5 → False (current)
0.5–0.7 → LLM fallback (GPT-4o-mini)
```

Экономия: NLI покрывает >70% случаев без LLM.

### Context Building [CODE VERIFIED]

```
max_context_tokens=2000; эвристика: 1 token ≈ 4 chars
[CURRENT] / [HISTORICAL] метки в блоках
Format: [Source]: Title | section_path\ntext
```

### Access Control [CODE VERIFIED]

```
3 caller types: internal / external / universal
internal: полный доступ (internal_only=True + internal_only=False)
external: только internal_only=False + allowed_root_pages scope
hmac.compare_digest(token, expected) ← constant-time comparison (нет timing attack)
6 internal root pages, 3 external root pages
```

### Retrieval Client [CODE VERIFIED]

```
Query expansion fallback: пустой результат → повторный запрос с expansion_variants=2
Relaxed threshold retry при пустом ответе
SLOW_RETRIEVAL_THRESHOLD=7.0s, RETRIEVAL_TIMEOUT=90.0s
```

### Вопросы интервью

**Q: Что такое BM42 и чем отличается от BM25?**  
> BM42 от Qdrant (fastembed) использует attention weights из small language model для sparse encoding — attention score ≈ importance weight для каждого токена. BM25 использует IDF-based term weighting из полного инвертированного индекса. BM42 не требует хранить полный inverted index и работает лучше на semantic n-grams.

**Q: Почему parent/child chunking?**  
> CrossEncoder reranker работает с child (точным, малым) для ranking. При enrichment fetchится parent (контекст) — balance точности и полноты. Без parent/child пришлось бы выбирать между точным поиском и богатым контекстом.

**Q: Как устроена `_deduplicate_parent_child`?**  
> Если child и его parent оба попали в результаты — удаляем тот, у которого score ниже. Child точнее, parent содержит тот же контент + контекст. Без дедупликации один контент появлялся бы дважды.

**Q: Как работает query expansion fallback?**  
> При пустых результатах retrieval повторяет запрос с `expansion_variants=2` (LLM генерирует 2 варианта формулировки). Если и это не помогло — relaxed threshold retry.

**Tech Stack:** Python 3.12, FastAPI, Qdrant, PostgreSQL, Confluence API, Sentence-Transformers/Torch, fastembed (BM42), OpenAI gpt-4o-mini, Terraform, asyncpg, trafilatura/BeautifulSoup, DynamoDB (ingestion lock)

---

---

# Группа 2: Commercial Experience — SoftTeco

> Dell-ноутбук. Репозитории недоступны на HP. Статус: DOC VERIFIED.

---

## 2.1 Court Transcript Classification

**Период:** февраль–март 2025 | **F1 = 0.886** (DOC VERIFIED: README, 7 transcript pairs; тип усреднения не указан)

### Архитектура [DOC VERIFIED]

```
main.py (CLI, Docker) → preproc.py (слияние абзацев)
→ local_classifier.py (LangGraph граф)
   ├── эмбеддинги кандидатов (nomic-embed-text, cosine similarity)
   ├── контекстное окно
   └── LLM double-check (опционально)
→ metric_calculation.py (accuracy, precision/recall, F1)
```

- **3 класса:** `legal_question`, `legal_answer`, `other`
- **Гибридный подход:** embeddings + правила + LLM-верификация (не обучается)
- **LLM:** `qwen2.5:7b`, `smollm2:1.7b` через Ollama
- **Embedding:** `nomic-embed-text` через Ollama; cosine similarity к прототипам классов
- **Почему local:** privacy (legal transcripts), cost, offline

**Tech Stack:** Python, LangChain, LangGraph, Ollama (qwen2.5:7b, smollm2, nomic-embed-text), cosine similarity, scikit-learn, Docker

---

## 2.2 Insurance RAG Bot (PoC)

**Период:** 18–20 марта 2025 | **PoC** — production не заявляется

Многоязычный (EN/AR) чат-бот: LangChain pipeline, `langdetect` → FAISS top-3 → GPT-3.5 с историей. Индекс: `.docx` FAQ + веб-страницы → чанки → OpenAI embeddings → FAISS. OCR через Tesseract.

**Tech:** Python, Flask, LangChain, OpenAI (chat+embeddings), FAISS, Tesseract, React/Vite

---

## 2.3 Logistics RAG Bot (PoC)

**Период:** март–апрель 2025 | **PoC** — production не заявляется

RAG ассистент по внутренним регламентам: Google Drive sync (service account), `text_loader.py`, `/update-vectors` endpoint, FAISS, GPT-4.

**Tech:** Python, Flask, LangChain, OpenAI GPT-4+embeddings, FAISS, Google Drive API, React/Vite/Tailwind

---

## 2.4 Image QC Toolkit

**Период:** июнь 2022 – июнь 2023 | Использовался в рабочем процессе; веса сохранены

### Архитектура [DOC VERIFIED]

- **Классификаторы:** ResNet152 (контент), VGG16 (pen-marker); замороженный backbone, Dense 1024-1024-512, 2 класса; fine-tuning локально + Colab
- **Выбросы:** `ImageSimilarity` (аHash, гистограммы, sentence-transformers); `alibi-detect OutlierAE` (автоэнкодер); IsolationForest
- **Размытие:** адаптированный Multiscale Blurry-Image-Detector (сторонний код + правки), датасет RealBlur
- **Data:** Azure Blob Storage, albumentations resize

> **Осторожно:** `blur/` и `otd/` — адаптированный сторонний код. Формулировка: "adapted an open-source blur detector and trained Keras blur classifiers on project data".

**Tech:** Python, TensorFlow/Keras, PyTorch, scikit-learn, alibi-detect, sentence-transformers, OpenCV, Pillow, albumentations, Azure Blob Storage

---

## 2.5 HR Bot on spaCy

**Период:** декабрь 2021 – февраль 2022

Корпоративный чатбот для Google Chat. Нестандартное решение: custom NER training (не intent classifier) — «сущности» = темы вопросов. `ru_core_news_sm 3.2`, размеченные HR-вопросы → `model/`. Flask webhook → Google Chat API.

**Tech:** Python, spaCy (custom NER training), Flask, Google Chat API

---

## 2.6 Tax-Law Corpus Prep

**Период:** октябрь–декабрь 2024

Парсинг ирландских налоговых источников (Tax Appeals Commission, VAT Consolidation Act 2010). VAT Act → иерархический JSON (Part/Chapter/Section). Только data prep, нет модели.

**Tech:** Python, BeautifulSoup, Selenium, pandas, openpyxl

---

## 2.7 Partner Directory Scraper

**Период:** июнь 2023

Пагинированный скрапер каталога e-commerce (~1 090 записей, 14 полей), JS-рендеринг через ScraperAPI.

**Tech:** Python, requests, BeautifulSoup, pandas, ScraperAPI

---

---

# Группа 3: Personal AI Products

> HP-ноутбук (частично). CODE VERIFIED где репозитории доступны.

---

## 3.1 MYKOLA AI

**Период:** сентябрь 2026 | Phase 0/1 реализован; LLM/STT/TTS — в планах

Privacy-first локальный голосовой ассистент. Единый audio canonical stream (sounddevice/PortAudio), VAD (WebRTC), детектор хлопков, wake word (openWakeWord, ONNX Runtime). Activation state machine: LOCAL / LOCAL_WEB / EXTERNAL. Акустическая калибровка. PySide6/Qt UI.

**Tech:** Python 3.11, PySide6/Qt, sounddevice/PortAudio, NumPy/SciPy, WebRTC VAD, openWakeWord + ONNX Runtime

---

## 3.2 AI Creative Evaluator

**Период:** ~май 2026 | Рабочий API

### Архитектура [CODE VERIFIED]

**9-критериальный scoring** (`scoring.py`, `evaluator.py`):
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
  + weight_overexplanation_risk * (100 - overexplanation_risk)  # инвертирован
)
return round(raw)
```

**Принцип:** OpenAI → structured output (Pydantic, 9 int) → Python считает score. LLM никогда не выполняет арифметику.

**Evaluation pipeline:**
```
1. _build_context_section() — cultural_references, tone_baseline
2. prepare_image_parts() — image_url / image_base64
3. extract_text_from_image() — Playwright screenshot → Tesseract OCR
4. evaluate_quality() ‖ analyze_audience_fit() (asyncio.gather)
5. compute_humor_quality_score() — детерминированный Python
6. generate_improved_variants()
```

**Tech:** Python 3.12, FastAPI, OpenAI API (structured output + vision), Pydantic, SQLAlchemy, Alembic, PostgreSQL, Playwright, Tesseract, Telethon, Docker

---

## 3.3 JobPlace Analytic

**Период:** апрель–октябрь 2026 | 216 git-коммитов | `jobplace.com.ua`

Multi-source платформа аналитики рынка труда Украины.

**Data sources [CODE VERIFIED]:**
- Вакансии: Telegram (Telethon, 31 канал), work.ua, Lobby X (WP REST API), djinni.co /jobs
- Резюме: work.ua каталог, djinni.co IT-специалисты, Telegram resume-каналы

**AI:** LangGraph с типизированным state + checkpointing; LLM через OpenAI-compatible (production: Cloudflare AI Gateway; fallback: Ollama); RAG-advisor через Qdrant; LLM не генерирует SQL

**Forecasting:** Bayesian Beta-prior, event correlations (mobilization → male roles demand; male emigration → supply outflow); auto-import из daily news clusters (JobPlace ↔ SPEKTR)

**Tech:** Python, Django/DRF, PostgreSQL, Qdrant + fastembed, LangGraph, Cloudflare AI Gateway, Telethon, Pandas/SciPy, rapidfuzz, Chart.js, Leaflet, Cloudflare Tunnel, Traefik, Docker, GitLab CI

---

## 3.4 JobPlace Workspace Platform

**Период:** июнь–сентябрь 2026 | 61 git-коммит

Multi-tenant AI-платформа рабочих пространств.

**DB isolation [CODE VERIFIED]:**
```python
provision_tenant(): создаёт tenant_db_{hash} + отдельную роль (least-privilege)
_engine_for(registry): per-request engine к tenant DB
# platform_db + per-tenant PostgreSQL в одном контейнере
```

**Backup [CODE VERIFIED]:** `ops/db-backup/backup.sh` → pg_dump каждые 6ч (`BACKUP_INTERVAL_HOURS`), хранятся 2 последних дампа; дампит `platform_db` + все `tenant_db_*`

**Environment guard [CODE VERIFIED]:** Pydantic `model_validator` `_refuse_placeholder_secrets` — при `ENVIRONMENT=staging|production` отказывает стартовать если JWT_SECRET, DB_ADMIN_PASSWORD и др. остаются `change-me-*`

**AI:** OpenAI-compatible LLM (mock → Ollama → внешние API), Qdrant, parser agent, policy enforcement layer

**Tech:** Python, FastAPI, PostgreSQL, Qdrant, Next.js, TypeScript, Tailwind, shadcn/ui, JWT, Google OAuth, WebSocket, cryptography/Fernet, bcrypt, Docker

---

## 3.5 RadarTerra

**Период:** октябрь 2026 | 82 test-файла | A2A + MCP стенд

Multi-agent chain без центрального оркестратора.

**Agents [CODE VERIFIED: `agents/`]:** `query_agent → parser_agent → analyzer_agent → reporter_agent` + `listing_verification_agent` + `market_intelligence_agent`  
**MCP servers [CODE VERIFIED: `mcp_servers/`]:** `realestate_mcp.py`, `comparables_mcp.py`, `telegram_mcp.py`  
**Workflow:** каждый агент знает только соседа (chain без центрального оркестратора)  
**A2A:** JSON-RPC, Agent Card discovery, `context_id`  
**LLM:** Ollama `qwen3:0.6b`, fallback режим  
**Observability:** OpenTelemetry API/SDK/OTLP → Jaeger; трейсинг A2A/MCP вызовов

**Tech:** Python, A2A SDK, MCP SDK, FastAPI, Ollama (Qwen3), SQLite, OpenTelemetry, Docker

---

## 3.6 DevLink / Remote Access Control Center

**Две реализации одной идеи:** удалённый AI dev gateway.

**DevLink (Node.js):** октябрь 2026 — Claude Code / Codex sessions → SSE → мобильный браузер. Turn отделён от SSE-соединения; replay при reconnect; approvals для destructive tool calls; PIN-логин.  
Tech: Node.js, Express 5, SSE, React 19 + TypeScript, `@anthropic-ai/claude-agent-sdk`, Cloudflare Tunnel

**Remote Access Control Center (Python):** август 2026 — реестр проектов, git-состояние, live Claude Code sessions, monitoring, approvals. Cloudflare Access JWT auth; systemd user unit; mobile-first PWA.  
Tech: Python, FastAPI, SQLite, PyJWT, Claude Agent SDK, tmux/pty, Git CLI, Cloudflare Tunnel/Access

---

## 3.7 ErikFreight

**Период:** октябрь 2026 | POC | `DRY_RUN=true` by default

AI-ассистент операций для грузовой логистики (США): обработка звонков/транскриптов, LLM-экстракция данных, HubSpot CRM preview. Demo-режим: без `LLM_API_KEY` → deterministic demo extractor с той же Pydantic-схемой.

**Tech:** Python 3.12, FastAPI, PostgreSQL, SQLAlchemy async, Alembic, Pydantic, React 18, TypeScript, Vite, Docker Compose

---

## 3.8 Crypto-Chat Prototype

**Период:** август 2023 (прототип), март–апрель 2025 (основной код)

Прототип text-to-GraphQL для блокчейн-аналитики. 5 тематических чатов, маршрутизация по ключевым словам → `GraphQLQueryGenerator` (LangChain PromptTemplate, `GraphQLAPIWrapper`). Работал на удалённом сервере с реальными блокчейн-данными во время разработки [USER CONFIRMED].

**Tech:** Python, FastAPI, LangChain, OpenAI API, GraphQL, React 19, Vite, Tailwind, ccxt, SQLite

---

---

# Группа 4: Government / Public Sector — Cyber Police

> Dell-ноутбук. DOC VERIFIED.

---

## 4.1 Telegram Corpus Analysis

**Период:** январь–апрель 2023 | PostgreSQL дамп ~9.7 ГБ

Прототип поиска по большому корпусу Telegram на RU/UK. Два подхода: семантическая близость (spaCy `ru_core_news_lg` лемматизация + word2vec/GloVe) + пересечение именованных сущностей (NER: MITIE + spaCy).

**Tech:** Python, spaCy, MITIE, PostgreSQL, pandas, word2vec/GloVe

---

## 4.2 Prozorro Scraper

**Период:** июнь–октябрь 2023 | 1 git-коммит

Двухэтапный Selenium-скрапер данных госзакупок ПО для информационной безопасности (Prozorro, Украина, коды ДК 021:2015). Только сбор данных: аналитики нет.

**Tech:** Python, Selenium (Firefox), BeautifulSoup, requests, pandas

---

## 4.3 CSV → Elasticsearch

**Период:** январь 2023 | Тестовое задание

CSV → JSON → Elasticsearch bulk API (21 запись клиентов).

**Tech:** Python, pandas, Elasticsearch (bulk), Vue + webpack

---

## 4.4 Drone Research

**Период:** февраль 2023 | Исследовательские ноутбуки

Два направления: (1) сшивка спутниковных тайлов по GPS-координатам (Google Static Maps API); (2) near-duplicate image retrieval: BiT embeddings (предобученная Keras модель) + LSH (random-projection hash tables). На реальных кадрах с дрона BiT не применялся.

> BiT модель (`flower_model_bit_0.96875`) — загруженная претренированная модель из Keras tutorial, не обученная автором.

**Tech:** Python, TensorFlow/Keras (BiT embeddings), LSH, Pillow, Google Maps Static API

---

---

# Группа 5: Militar

> **ВАЖНО:** Военный контекст. Не раскрывать: перехваты, позывные, координаты, структуры, личный состав, конкретные операции, источники данных. Для публичного CV: "Radio Communication Text Analytics Pipeline" (не "Radio Intercept Analytics").

---

## 5.1 SPEKTR News Forecasting

**Период:** май–июль 2026 | 141 git-коммит | CODE VERIFIED  
**Статус:** реализован end-to-end; качество прогнозов не подтверждено

> Детальный LLM-раздел в [Self-Hosted LLM Experience](#self-hosted-llm-engineering-experience).

### Pipeline overview

```
Ingestion: GDELT, MediaCloud, Telethon
  → language detection → topic filter → NER → entity extraction

Processing: embeddings → daily clusters
  → cross-day links → temporal_trends
  → argument map (nodes/edges)

LLM phases:
  FAST (7b):   topic classify, relation classify, cluster summary, explainer
  HEAVY (14b): post-merge dedup, scenarios, forecast cards, reports
  SCHEDULED:   qwen3.6 2× daily (00:02, 13:30 UTC)

Storage: PostgreSQL + pgvector (articles, clusters) + Qdrant (search)

Output: FastAPI + static frontend
  clusters / trends / reports / argument maps / scenarios
```

### Clustering [CODE VERIFIED]

**Similarity:**
```
score = (cosine_embedding × 0.5) + (entity_jaccard × 0.3) + (topic_jaccard × 0.2)
```

**Temporal link scoring:**
```
w_embedding(0.35) + w_entity(0.25) + w_topic(0.15) + w_track(0.15) + w_transition(0.10)
```

**Qdrant collections:** `daily_clusters` (cosine, 1024-dim), `argument_nodes`

### Deployment [CODE VERIFIED]

```
docker-compose: postgres (pgvector/pgvector:pg16), qdrant, pgadmin, app, cloudflared
ollama-custom: системный сервис хоста (вне Docker)
cloudflared: named tunnel через TUNNEL_TOKEN
healthcheck app: urllib.request.urlopen('http://127.0.0.1:8060/')
```

**Tech:** Python 3.12, PostgreSQL + pgvector, Qdrant, Sentence-Transformers/Torch, Ollama (Qwen2.5), FastAPI, APScheduler, GDELT, MediaCloud, Telethon, spaCy, structlog, Docker

---

## 5.2 Radio Embedding Factory

**Период:** сентябрь 2026 | 1 git-коммит | CODE VERIFIED  
**Статус:** Milestone 1 реализован; Milestone 2–6 (обучение, benchmark) не начаты

Инструмент подготовки датасета для embedding-модели на основе транскрибированных текстов.

**Dataset stats:**
- 5 739 canonical сцен → 5 590 использовано в pipeline
- 57 793 contextual units (57 350 turns + 443 `no_turns_detected`)
- 2 813 candidate pairs
- splits: 1 150 + 1 213 + 450 + 914

**Splits:** group-aware split + temporal holdout. **leakage pass=true** (подтверждено `leakage_report.json`).

**Review queue:** accept/reject/edit → Gold Set = 0 (не использовался).

**API:** FastAPI `127.0.0.1:8901` → health/report/samples/leakage/pairs/review/gold

**Важно:** `sentence-transformers`, `torch`, `scikit-learn` объявлены как optional-зависимости группы `train`. В `src/` нет ни одного импорта. NOT USED.

**Tech:** Python 3.12, FastAPI, pydantic, openpyxl (доменный словарь)

---

## 5.3 Delivery EDA / Forecast

**Период:** сентябрь 2026 | Нет git | Streamlit, local only

Прогноз количества доставок на следующие 24 часа из DOCX-журналов. `python-docx` → нормализация → HIST/CURRENT-признаки → scikit-learn + joblib. Аномалии, новые адресаты, сдвиг категорий. Объяснение прогноза.

**Tech:** Python 3.12, Streamlit, pandas, NumPy, scikit-learn, python-docx, Matplotlib, PyArrow, joblib

---

## 5.4 static-moov

**Период:** сентябрь 2026 | 6 git-коммитов | CODE VERIFIED  
**Инвариант:** no-cloud (Ollama); тест на это есть.

8-этапный ETL-pipeline: Excel → episodes → speaker attribution → communication groups → event engine → scenes → analytics → visualization.

**Важно:** Владелец canonical contract `output_v2`, который читает Radio Embedding Factory.

### Pipeline [CODE VERIFIED]

```
Stage 1: загрузка + дедупликация Excel
Stage 2: очистка, разбиение на реплики
Stage 3: нормализация позывных (псевдонимизация)
Stage 4: атрибуция говорящих (L0–L3: правила + LLM)
Stage 5: события
Stage 6: сборка сцен
Stage 7: analytics (Leiden community detection, networkx, frequency groups)
Stage 8: plays, карта перемещений
```

**LLM:** Ollama `qwen3:8b` — только спорные случаи атрибуции. OpenAI-overlay помечен legacy.

**Analytics:** Leiden/igraph (коммьюнити детекция в коммуникационных графах), networkx (топология сети).

**API/UI:** FastAPI `127.0.0.1:8900`, React 19 + Vite + Tailwind + MapLibre GL.

**Tech:** Python 3.12, networkx, igraph + leidenalg, FastAPI, Ollama (qwen3:8b), React + TypeScript, MapLibre GL, openpyxl

---

## 5.5 News Analyzer (OSINT)

**Период:** август 2025 | Нет git | CLI-инструмент

CLI-пайплайн сбора украинских новостей (requests + BeautifulSoup + lxml), нормализация времени и дат, OpenAI API с OSINT-промптом, батчи с задержками, генерация `.txt`-отчётов.

**Tech:** Python 3.12, requests, BeautifulSoup, lxml, OpenAI API

---

## 5.6 Gurnalu Secure Storage

**Период:** сентябрь 2026 | Нет git | CODE VERIFIED

Self-hosted хранилище служебной документации. Иерархический RBAC, версионирование, шифрование at rest, WebAuthn/passkey.

### WebAuthn [CODE VERIFIED]

Ручная реализация без высокоуровневых WebAuthn-библиотек:
- CBOR-разбор attestation через `cbor2`
- Подпись через `cryptography` (ES256/ES384/ES512/RS256/EdDSA)
- Replay protection, CSRF/Origin checks, rate limit, security headers

**Обе библиотеки обязательны:** `cbor2` для COSE-разбора + `cryptography` для подписей.

### Шифрование [CODE VERIFIED]

```python
# encryption_service.py
AESGCM из cryptography.hazmat
Уникальный nonce 12 байт на файл
ENCRYPTION_MASTER_KEY ровно 32 байта
```

### Backup [CODE VERIFIED]

```
backup.py: SQLite online backup API → tar-архив → AES-256-GCM → файл .gurnalu
Запуск: python -m app.backup
inspect-режим без расшифровки
```

### Admin CLI [CODE VERIFIED]

```
manage.py: gurnalu-manage create-admin <username> <password> [--email ...]
WebAuthn требует secure context (https / localhost) — passkey step-2 после password
```

**Tech:** Python, FastAPI, SQLite, SQLAlchemy, AES-256-GCM (cryptography), cbor2, WebAuthn, React 18 + TypeScript, Ant Design, Nginx, Docker

---

## 5.7 Mooving Pugach

**Период:** август–октябрь 2026 | CODE VERIFIED  
**Статус:** DIS + MapForge работают; HSIS/OIS — заглушки

> Детальный LLM-раздел в [Self-Hosted LLM Experience](#self-hosted-llm-engineering-experience).

### Сервисы [CODE VERIFIED]

| Сервис | Порт | Тесты | Статус |
|---|---|---|---|
| DIS (Doctrine Intelligence Service) | `:8001` | 610 (DIS.md явно: "610 тестов"; 581 `def test_` × parametrize) | РАБОТАЕТ |
| MapForge | `:8002` | 433 (MAPFORGE.md явно: "433 теста"; 266 `def test_` × parametrize) | РАБОТАЕТ |
| HSIS | заглушка | — | НЕТ КОДА |
| OIS | заглушка | — | НЕТ КОДА |
| remote-dev | `:8817` | — | Gateway + frontend |

### DIS (Doctrine Intelligence Service)

**Embedding flow:**
```
pipelines/build_retrieval_index.py
  → Embedder.embed(texts)
  → batch_size=32 → POST /v1/embeddings (OpenAI-compatible)
  → qwen3-embedding:0.6b (1024-dim)
  → Qdrant.upsert(collection="doctrine_passages")
```

**Query flow:**
```
RetrievalService.retrieve(question)
  → embedder.embed_one(question)
  → QdrantIndex.search() / EmbeddingIndex.search()
  → (source-filtered) top-K passages
  → LLM composing answer (hosted OpenAI default)
```

**Qdrant config:**
```
Port: 6343 (нестандартный — 6333 и 6340 уже заняты)
Collection: doctrine_passages
Distance: Cosine
Metadata: chunk_id, source_id, section_ref, text
Point ID=0: {"model": "qwen3-embedding:0.6b"} (mismatch detection)
source_id index: keyword field (source-filtered search)
```

### MapForge (Geospatial Map Compiler)

Геопространственный компилятор карт миссии. Требует системных GDAL+PROJ. Кэш тайлов.

**Tech:** Python 3.12, FastAPI, GDAL/PROJ, shapely, pyproj, rasterio, rioxarray, geopandas, H3, Typer CLI

### Вопросы интервью

**Q: Почему Qdrant port 6343 вместо стандартного 6333?**  
> На той же машине уже запущены Qdrant на 6333 (для одного проекта) и 6340 (для другого). 6343 — следующий свободный порт. Нет конфликтов.

**Q: Как DIS работает с cross-language (EN corpus + RU/UK queries)?**  
> `qwen3-embedding:0.6b` — multilingual модель с cross-lingual embedding space. EN корпус (Sun Tzu, Clausewitz) индексируется, RU/UK вопросы эмбеддируются в то же пространство.

**Tech:** Python 3.12, FastAPI, Qdrant, Ollama embeddings (qwen3-embedding:0.6b), React 19 + TypeScript + MapLibre GL, GDAL, rasterio, geopandas, H3, Docker

---

## 5.8 Radio Embedding Encoder

**Период:** сентябрь 2026 | Нет git | Запуск на другой машине

Доменная embedding-модель для шумной русской разговорной речи.

### Dataset

- 5 таблиц → 4 604 raw rows → 4 590 episodes → 19 072 contextual units
- 25 898 пар (positive / hard negative / easy negative)
- Консервативное разбиение текста без принудительного разрезания
- Доменный лексикон мата/сленга (unit-wise)

### Training

- Base: `DeepPavlov/distilrubert-base-cased-conversational`
- Framework: sentence-transformers, собственные losses/callbacks
- 3 сохранённых эксперимента: `baseline`, `exp_001_e1_w0` (E1), `exp_002_e4_w0` (E4)

### Benchmark — важные оговорки

| Benchmark | Метрика | Значение | Статус |
|---|---|---|---|
| v1 (`metrics.obsolete.json`) | Spearman baseline | 0.219 | **УСТАРЕЛ — не использовать** |
| v1 (`metrics.obsolete.json`) | Spearman E1 | 0.439 | **УСТАРЕЛ — не использовать** |
| v2 (`metrics.json`) | reviewed | false | текущий |
| v2 (`metrics.json`) | n_pos (semantic positives) | 0 | текущий |

**v2: human review не проводился** → semantic quality improvement **не подтверждён**. Только proxy-separation внутри same-episode/hard-negative пар. Значения 0.219→0.439 **не рекомендуются** для публичного CV.

**Tech:** Python 3.12, sentence-transformers, PyTorch, Hugging Face Transformers, NumPy/SciPy, Matplotlib, openpyxl

---

## 5.9 Future War Simulator

**Период:** сентябрь 2026 | Ранний PoC | Симуляция не реализована

Unity 6000.5.3f1 / URP 17.5. Только 2 tutorial-скрипта; собственного C# кода нет. Спецификация переиспользуемой 3D-сцены для симуляции роботов/дронов/сенсоров и Unity–agent/MCP интеграции.

**Tech:** Unity 6, URP, C#, Unity Input System, AI Navigation

---

---

# Технологический профиль

## LLM и AI Orchestration

| Технология | Проекты | Тип |
|---|---|---|
| OpenAI GPT-4o-mini | AEA (G1), RAG (G1), AI Creative (G3), News Analyzer (G5) | Hosted LLM |
| OpenAI GPT-4 | Logistics RAG (G2) | Hosted LLM |
| OpenAI GPT-3.5 | Insurance RAG (G2), Court Transcript early (G2) | Hosted LLM |
| Cloudflare AI Gateway | JobPlace Analytic production (G3) | LLM gateway |
| Ollama (generative) | SPEKTR qwen2.5:7b+14b+qwen3.6 (G5), static-moov qwen3:8b (G5) | Self-hosted |
| Ollama (embedding) | Mooving Pugach qwen3-embedding:0.6b (G5) | Self-hosted |
| Ollama (local LLM PoC) | Court Transcript (G2), RadarTerra (G3), Workspace fallback (G3), JobPlace fallback (G3) | Self-hosted |
| LangGraph | AEA (G1), Court Transcript (G2), JobPlace Analytic (G3) | Orchestration |
| LangChain | Court Transcript (G2), Insurance RAG (G2), Logistics RAG (G2), Crypto-Chat (G3) | LLM framework |
| A2A + MCP | RadarTerra (G3) | Multi-agent |
| Claude Agent SDK | DevLink (G3), Remote Access (G3) | Agent integration |

## Embeddings и Vector Search

| Технология | Проекты | Dim | Notes |
|---|---|---|---|
| Qwen3-Embedding-4B | RAG Service (G1) | 2560 | Текущая активная |
| Qwen3-Embedding-0.6B | SPEKTR (G5) | 1024 | sentence-transformers, local GPU |
| qwen3-embedding:0.6b (Ollama) | Mooving Pugach (G5) | 1024 | HTTP /v1/embeddings, CPU |
| multilingual-e5-large | SPEKTR historical (G5) | 1024 | Заменена Qwen3 |
| nomic-embed-text | Court Transcript (G2) | - | Ollama |
| BM42 (fastembed, Qdrant) | RAG Service (G1) | sparse | Sparse search |
| OpenAI embeddings | Recommendation (G1), Insurance RAG (G2) | - | Hosted |
| sentence-transformers | RAG (G1), Image QC (G2), Encoder (G5) | var | Local |
| Qdrant | RAG (G1), JobPlace (G3), Workspace (G3), SPEKTR (G5), Pugach (G5) | - | Vector DB |
| pgvector | Recommendation (G1), SPEKTR (G5) | - | PostgreSQL extension |
| FAISS | Insurance RAG (G2), Logistics RAG (G2) | - | In-memory |

## Backend и Infrastructure

| Технология | Проекты |
|---|---|
| FastAPI | G1 (all), G3 (most), G5 (most) |
| Django + DRF | G3 (JobPlace Analytic) |
| Flask | G2 (Insurance RAG, Logistics RAG, HR Bot) |
| Node.js + Express | G3 (DevLink) |
| PostgreSQL | G1 (all), G3 (JobPlace, Workspace, AI Creative, ErikFreight), G4 (Telegram), G5 (SPEKTR) |
| SQLite | G3 (Remote Access, RadarTerra, Crypto-Chat), G5 (Gurnalu) |
| AWS ECS Fargate + ECR | G1 (all three) |
| Terraform | G1 (Recommendation, RAG) — не AEA |
| Docker Compose | почти все |
| RabbitMQ / Amazon MQ | G1 (AEA, Recommendation) |
| Cloudflare Tunnel | G1 (RAG), G3 (JobPlace, Workspace, DevLink), G5 (SPEKTR, Pugach) |
| Bitbucket Pipelines | G1 (AEA, Recommendation, RAG) |
| GitLab CI | G3 (JobPlace) |

## Security

| Технология | Проект | Детали |
|---|---|---|
| WebAuthn / CBOR / COSE | Gurnalu (G5) | Ручная реализация, cbor2 + cryptography |
| AES-256-GCM | Gurnalu (G5) | files at rest + backup |
| Fernet | Workspace (G3) | tenant secrets |
| hmac.compare_digest | RAG Service (G1) | constant-time token comparison |
| JWT + Google OAuth | Workspace (G3), Remote Access (G3) | |
| TLS 1.3 + Nginx | Gurnalu (G5) | |
| Cloudflare Access JWT | Remote Access (G3) | |

## Geospatial

| Технология | Проект |
|---|---|
| GDAL/PROJ | Mooving Pugach MapForge (G5) |
| rasterio + rioxarray | Mooving Pugach MapForge (G5) |
| geopandas + shapely | Mooving Pugach MapForge (G5) |
| H3 (Uber) | Mooving Pugach MapForge (G5) |
| MapLibre GL | RadarTerra (G3), Pugach (G5), static-moov (G5) |
| Leaflet | JobPlace Analytic (G3) |

---

---

# Cross-Cutting Technical Topics

## Multi-tenancy patterns

| Проект | Изоляция | Evidence |
|---|---|---|
| AEA (G1) | Per-tenant PostgreSQL database pools (OAuth → tenant → isolated pool) | CODE VERIFIED |
| Workspace Platform (G3) | Per-tenant PostgreSQL БД (`provision_tenant()`, `_engine_for()`) | CODE VERIFIED |
| RAG Service (G1) | Per-caller service tokens + `allowed_root_pages` scope | CODE VERIFIED |

## LangGraph usage

| Проект | Checkpoint | State schema | Notes |
|---|---|---|---|
| AEA (G1) | AsyncPostgresSaver | `{last_turn, pending, thread_id}` | 4 ноды, conditional edges |
| Court Transcript (G2) | - | - | LangGraph граф для classify/double-check |
| JobPlace Analytic (G3) | checkpointing | типизированный state | AI Chat + Advisor |

## Deterministic aggregation (LLM не выполняет арифметику)

| Проект | LLM output | Python computation |
|---|---|---|
| AI Creative Evaluator (G3) | 9 int subscores (Pydantic structured output) | `compute_humor_quality_score()` |
| AEA (G1) | intent + entities | SQL queries, routing — детерминированный код |
| RAG Service (G1) | historical/current label | reranking + context building — Python |

## Structured JSON output from LLM

| Проект | Метод | Fallback |
|---|---|---|
| AEA (G1) | `langchain-openai` structured output | - |
| AI Creative (G3) | OpenAI structured output + Pydantic | - |
| SPEKTR (G5) | `format="json"` + `_loads()` + `json_repair` | fallback на другую модель |
| Pugach DIS (G5) | `format="json"` + `statement_parsing.py` | - |

## Production deployment patterns

| Проект | Платформа | Evidence |
|---|---|---|
| AEA (G1) | AWS ECS Fargate (dev + production) | USER CONFIRMED + operational logs |
| Recommendation (G1) | AWS ECS Fargate (production traffic, ~30s update) | USER CONFIRMED |
| RAG Service (G1) | AWS ECS Fargate + AWS VPC | CODE/CONFIG VERIFIED |
| JobPlace Analytic (G3) | VPS + Traefik + Cloudflare Tunnel | DOC VERIFIED |

---

---

# Готовые ответы на типичные вопросы интервью

## "Расскажите о самом сложном AI/ML проекте"

**SPEKTR + Mooving Pugach** — эволюция от монолитного pipeline с двумя Ollama-моделями (SPEKTR: 7b fast + 14b heavy + qwen3.6 scheduled, VRAM management) к независимым микросервисам (Pugach: Ollama embedding-only via stdlib urllib, OpenAI default для generative). Ключевые сложности: управление VRAM при двух моделях (ensure_only + polling /api/ps), qwen3 `<think>` блоки ломали JSON (think=False), 1800-секундный timeout для CPU-inference, CPU embedds ~1 passage/sec требовал батчинга с 600s timeout.

## "Опыт с production ML systems"

**ExpoPlatform:** 3 сервиса на AWS ECS Fargate (production-трафик подтверждён). Recommendation Service: ~30s update, 0.3–2s serving, горизонтальное масштабирование через ECS tasks. ScoringParams как JSONB — тюнинг без деплоя. AEA: multi-tenant с connection pooling, LangGraph checkpointing на PostgreSQL, 704 test-функции.

## "Опыт с RAG"

**ExpoPlatform RAG Service:** Hierarchical chunking (3 стратегии), hybrid search (Qwen3-Embedding-4B dim=2560 + BM42 sparse через fastembed), CrossEncoder reranking (ms-marco + torch.sigmoid), NLI + LLM двухуровневый query analyzer, constant-time HMAC token auth, 3 типа caller с разным доступом. **JobPlace Analytic:** Qdrant RAG-advisor. **Insurance RAG, Logistics RAG (PoC):** FAISS + LangChain.

## "Опыт с embedding models"

4 уровня опыта:
1. **Selection + deployment:** Qwen3-Embedding-4B для RAG (dim=2560), выбор из 9 candidates
2. **Pipeline integration:** BM42 (sparse, fastembed), CrossEncoder reranking, hybrid merge
3. **Self-hosted serving:** Qwen3-Embedding-0.6B через sentence-transformers (local GPU, SPEKTR); qwen3-embedding:0.6b через Ollama HTTP (CPU, Pugach)
4. **Fine-tuning + evaluation:** Radio Embedding Encoder — dataset construction, pair mining, hard negatives, fine-tuning distilrubert; benchmark v2 (ограничение: reviewed=false, n_pos=0)

## "Опыт с multi-agent systems"

**RadarTerra:** A2A protocol (JSON-RPC, Agent Card), MCP tool servers, chain без central orchestrator, OpenTelemetry → Jaeger. **JobPlace Analytic:** LangGraph workflow. **AEA:** LangGraph + AMQP RPC с Recommendation Service (implicit multi-service agent pattern).

## "Почему local LLM vs cloud API?"

Несколько мотиваций по проектам:
- **Privacy/security:** Court Transcript (legal transcripts нельзя в облако), static-moov (военный домен, no-cloud invariant), Pugach (offline alternative для sensitive corpus)
- **Cost:** большие batch-задачи с повторяющимися промптами (SPEKTR)
- **Latency/offline:** Court Transcript (offline Docker container), static-moov
- **Experiment:** RadarTerra, Workspace fallback
- **Evolution:** SPEKTR начинался с hosted → перешёл на local для контроля

---

# Открытые вопросы

1. **OLLAMA_MERGE_MODEL в .env production SPEKTR:** `.env.example` не задаёт `OLLAMA_MERGE_MODEL` — фактическое значение в рабочем .env неизвестно. Код использует fallback `ollama_merge_model or ollama_model` (т.е. 7b если 14b не задан).
2. **qwen3.6 — реальное имя модели:** в коде `"qwen3.6:latest"` как default если `ollama_merge_model` не задан. Существование такого имени в Ollama registry не проверялось.
3. **DOCTRINE_LLM_MODEL в Pugach offline runs:** `settings.llm_model` намеренно `None` по умолчанию; конкретная модель для offline не зафиксирована (только комментарий с `llama3.1` как пример).
4. **Encoder benchmark v2:** `reviewed=false`, `n_pos=0` — semantic improvement не подтверждён. Значения v1 (0.219→0.439 Spearman) устарели. Не использовать в публичном CV.
5. **Court Transcript F1=0.886:** тип усреднения (micro/macro/weighted) не указан; конфигурация LLM не документирована. Только из README Dell-ноутбука.
6. **Terraform авторство:** в Recommendation + RAG Service — не подтверждено личное авторство. Перечислять в tech stack, не заявлять самостоятельную IaC-разработку.

---

*AI_ENGINEERING_INTERVIEW_KNOWLEDGE_BASE_v1.md создан 2026-11-28*  
*Источники: MASTER_PROJECT_PORTFOLIO.md v1.4, SPEKTR_PUGACH_OLLAMA_TECHNICAL_AUDIT.md, source repos HP*  
*31 проект, 5 групп, CODE/DOC VERIFIED с метками*
