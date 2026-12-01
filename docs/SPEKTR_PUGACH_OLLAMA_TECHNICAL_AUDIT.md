# SPEKTR → Mooving Pugach: Technical Audit
**Аудит выполнен:** 2026-11-26  
**Репозитории:**
- SPEKTR: `/home/nik/work/my/jobplace/news_forecast/docker_volumes/news_forecasting/`
- Pugach: `/home/nik/work/my/militar/mooving_pugach/`
- `open_promin/mooving_pugach` — **другой проект** (Ontology Intelligence Platform spec), не имеет отношения к аудиту.

---

## Part 1. Executive Summary

**SPEKTR** (май–июль 2026) — модульный многоэтапный аналитический pipeline для новостей: ingest → normalize → cluster → temporal trends → argument map → LLM-reports → forecasting. Две генеративные Ollama-модели работали в параллель: быстрая `qwen2.5:7b-instruct-q4_K_M` для потоковых задач и тяжёлая `qwen2.5:14b` (`OLLAMA_MERGE_MODEL`) для качественных задач (сценарии, отчёты, post-merge). Дополнительно: экспериментальная `qwen3.6:latest` (~27GB MoE) для редких scheduled-задач. Embedding-модель: эволюция `intfloat/multilingual-e5-large` → `Qwen3-Embedding-0.6B` (1024-dim, sentence-transformers). Ollama запускалась вне Docker как системный сервис (`ollama-custom`) с CUDA 0,1; embedding-модель на GPU 2.

**Mooving Pugach** (август–октябрь 2026) — система прогноза перемещений с четырьмя независимыми сервисами. Работающие: DIS (Doctrine Intelligence Service) и MapForge. Ollama используется только в DIS: **исключительно embedding-модель** `qwen3-embedding:0.6b` через OpenAI-совместимый endpoint `/v1/embeddings` (stdlib `urllib`, без SDK). Генеративный Ollama-экстрактор реализован, но **не является default'ом** (default — hosted OpenAI extractor для публичного корпуса). Qdrant — основное векторное хранилище с файловым fallback-индексом (JSONL).

**Эволюция SPEKTR → Pugach:** переход от ollama Python SDK к чистому stdlib urllib; от SentenceTransformer (CPU/GPU) к Ollama embedding endpoint; от одного проекта ко многим независимо деплоящимся сервисам; от `pgvector` + Qdrant к Qdrant-only для векторного поиска.

---

## Part 2. Model Inventory

| Model | Project | Стадия | Тип | Назначение | Evidence |
|---|---|---|---|---|---|
| `mistral:7b-instruct-q4_K_M` | SPEKTR | HISTORICAL (ранняя) | Generative | Первичная LLM до рефакторинга | `.env.example` git diff в `6c1eabb` |
| `qwen2.5:32b` | SPEKTR | HISTORICAL (MVP) | Generative | Первый MVP forecaster (без GPU → 2-3 мин/запрос) | `src/pipeline/forecaster.py` в commit `67dfc01`, timeout увеличен в `bd62f70` |
| `qwen2.5:7b-instruct-q4_K_M` | SPEKTR | CONFIRMED (current fast) | Generative | `settings.ollama_model` — быстрые задачи: topic classify (LLM fallback), relation classifier, cluster summary, explainer | `config/settings.py:71`, `scripts/process_recent_window.py:12` |
| `qwen2.5:14b` | SPEKTR | CONFIRMED (current heavy) | Generative | `settings.ollama_merge_model` — сценарии, forecast cards, post-merge cluster dedup, аналитические отчёты | `scripts/run_heavy_phase.py:2`, `scripts/build_scenarios_daily.py:8`, `src/forecasting/cards.py:133` |
| `qwen3.6:latest` | SPEKTR | CONFIRMED (scheduled) | Generative | Scheduled heavy verification (02:00 и 13:30 UTC, дважды в сутки) — storylines + scenarios + reports | `src/forecasting/heavy_analysis.py:27`, `config/forecasting.yaml:6`, `src/scheduler.py:129` |
| `intfloat/multilingual-e5-large` | SPEKTR | HISTORICAL (replaced) | Embedding | Первичная embedding-модель (sentence-transformers) | git diff `d2e3db0 src/models/embeddings.py`, `scripts/setup_models.py:43` |
| `Qwen3-Embedding-0.6B` | SPEKTR | CONFIRMED (current) | Embedding | Текущая embedding-модель: 1024-dim, `lasttoken pooling`, loaded via sentence-transformers с local path | `src/models/embeddings.py:6-16`, commit `d2e3db0` |
| `qwen3-embedding:0.6b` | Pugach DIS | CONFIRMED | Embedding | Единственная Ollama-модель в Pugach — embeddings для доктринального корпуса через `/v1/embeddings` | `services/doctrine/config/settings.py:DEFAULT_EMBED_MODEL`, `docker-compose.yml:DOCTRINE_EMBED_MODEL` |
| OpenAI (`DOCTRINE_LLM_MODEL`) | Pugach DIS | CONFIRMED (default) | Generative | Экстракция statements из корпуса (default provider = openai) | `services/doctrine/adapters/extraction/__init__.py:DEFAULT_PROVIDER="openai"` |
| Ollama (`DOCTRINE_LLM_MODEL`) | Pugach DIS | CONFIRMED (alternative) | Generative | Offline альтернатива для корпусов, которые нельзя отправлять в облако; не default | `services/doctrine/adapters/extraction/ollama_extractor.py` |

**Вывод по двум generative-моделям SPEKTR:**
- **Быстрая:** `qwen2.5:7b-instruct-q4_K_M` → `settings.ollama_model`
- **Тяжёлая:** `qwen2.5:14b` → `settings.ollama_merge_model` (пустая строка по умолчанию — нужно выставить в .env)
- Эволюция: `mistral:7b` (оригинальный рефактор) → `qwen2.5:7b` → добавлен `qwen2.5:14b` как merge_model → эксперименты с `qwen2.5:32b` (отброшен — слишком медленный без GPU) → `qwen3.6` для scheduled-задач.

---

## Part 3. Ollama Architecture

### SPEKTR

**Запуск Ollama:** вне Docker, как системный сервис `ollama-custom`:
```
/etc/systemd/system/ollama-custom.service
  OLLAMA_HOST=0.0.0.0:5000
  CUDA_VISIBLE_DEVICES=0,1
  OLLAMA_KEEP_ALIVE=-1
```
CONFIRMED: `README.md` → раздел "Ollama".

**Интеграция:** Python SDK `ollama>=0.4` (`pyproject.toml:30`), `ollama.Client(host=...)`.

**Endpoint:** `/api/chat` (через `client.chat()`) — CONFIRMED: `src/llm/client.py:46,67`

**Дополнительный endpoint для unload:** `POST /api/generate` с `keep_alive=0` — CONFIRMED: `src/llm/model_manager.py:52`

**Дополнительный endpoint для мониторинга:** `GET /api/ps` (список загруженных моделей) — CONFIRMED: `src/llm/model_manager.py:38`

**Параметры вызовов (`src/llm/client.py`):**
```python
client.chat(
    model=selected_model,
    messages=[...],
    format="json",
    options={"temperature": temperature, "num_predict": num_predict},
    keep_alive=keep_alive,  # опционально
    think=False,            # для qwen3-series
)
```
CONFIRMED: `src/llm/client.py:49-67`

**Host:** `settings.ollama_host = "127.0.0.1:5000"` — нестандартный порт (не 11434), Ollama проксирована.

### Pugach (DIS)

**Запуск Ollama:** вне Docker, как локальный сервис на хосте. Контейнер doctrine достигает его через `host.docker.internal:11434`. CONFIRMED: `docker-compose.yml:DOCTRINE_EMBED_BASE_URL=http://host.docker.internal:11434/v1`

**Интеграция embeddings:** stdlib `urllib` (без SDK, без httpx, без requests) → OpenAI-compatible endpoint.
CONFIRMED: `services/doctrine/adapters/retrieval/embedder.py:21-24`

**Endpoint embeddings:** `POST {base_url}/embeddings` → `http://host.docker.internal:11434/v1/embeddings` (OpenAI wire format).
CONFIRMED: `embedder.py:83`

**Endpoint generative (Ollama extractor):** `POST {base_url}/api/generate` (не OpenAI-compatible, нативный Ollama API).
CONFIRMED: `services/doctrine/adapters/extraction/ollama_extractor.py:117`

**Параметры Ollama extractor:**
```python
{
    "model": self.model,
    "prompt": build_prompt(fragment),
    "stream": False,
    "format": "json",
    "think": False,
    "options": {
        "temperature": 0.0,
        "num_ctx": 6144,  # явно задан — Ollama default 4096 недостаточен
    }
}
```
CONFIRMED: `ollama_extractor.py:95-113`

**Ключевое архитектурное решение Pugach:** `base_url` для embeddings — `/v1`, для генеративного — `/api/generate`. Это разные endpoints на одном Ollama сервере.

---

## Part 4. Model Deployment

### SPEKTR

**Docker-compose сервисы:** `postgres` (pgvector/pgvector:pg16), `qdrant`, `pgadmin`, `app`, `cloudflared`.
Ollama **отсутствует** в docker-compose — системный сервис хоста. CONFIRMED: `docker-compose.yml`.

**App контейнер:** подключается к Ollama по `OLLAMA_HOST` из `.env`:
```env
OLLAMA_HOST=127.0.0.1:5000
OLLAMA_MODEL=qwen2.5:7b-instruct-q4_K_M
# OLLAMA_MERGE_MODEL не задан в .env.example — нужно выставить qwen2.5:14b
```
CONFIRMED: `.env.example:26-28`, `.env:OLLAMA_HOST/OLLAMA_MODEL`

**GPU allocation (из `.env.example`):**
```env
GPU_TOPIC_LLM=0
GPU_EMBEDDINGS=1
GPU_NER=2
EMBEDDING_GPU=2  # Ollama (GPU 0,1) не конфликтует с embedding (GPU 2)
```
CONFIRMED: `config/settings.py:61-62`, `.env.example:14-16`

**Загрузка моделей:** `scripts/setup_models.py` — `subprocess.run(["ollama", "pull", model])`.
CONFIRMED: `scripts/setup_models.py:37`

**Embedding-модель (SPEKTR):** Qwen3-Embedding-0.6B загружается по **локальному пути** (не из HuggingFace Hub):
```python
MODEL_PATH = "/home/ml/work/expoplatform/expoplatform-CHATBOT/rag-service/models/models--Qwen--Qwen3-Embedding-0.6B/snapshots/c54f2e6e..."
```
CONFIRMED: `src/models/embeddings.py:9-14` — модель переиспользуется из другого проекта (RAG Service).

**Health check app:** `python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8060/').read()"` — CONFIRMED: `docker-compose.yml`.

### Pugach

**Docker-compose сервисы:** `doctrine`, `qdrant` (port 6343, не стандартный — машина уже использует 6333 и 6340), `frontend`, `cloudflared`.
CONFIRMED: `docker-compose.yml`.

**Ollama:** работает на хосте, доступен контейнеру через `extra_hosts: host.docker.internal:host-gateway`.
CONFIRMED: `docker-compose.yml:DOCTRINE_EMBED_BASE_URL=http://host.docker.internal:11434/v1`.

**Embedding timeout:** 600 секунд — CPU embedds ~1 пассаж/сек, batch может занять часы.
CONFIRMED: `services/doctrine/config/settings.py:DEFAULT_EMBED_TIMEOUT_SECONDS=600`

**LLM timeout (Ollama extractor):** 1800 секунд — измерено: 8B-модель на CPU = 826 сек на один фрагмент (3311 prompt + 591 generated токенов при 11 t/s и 1.2 t/s).
CONFIRMED: `services/doctrine/config/settings.py:DEFAULT_LLM_TIMEOUT_SECONDS=1800`

**num_ctx:** 6144 (явно выставлено). Ollama default 4096 вызывал silent truncation JSON-ответов.
CONFIRMED: `services/doctrine/config/settings.py:DEFAULT_LLM_NUM_CTX=6144`

---

## Part 5. Inference Optimization

### 5.1 Keyword-first classification с LLM fallback (SPEKTR)

**Где:** `src/topics/classifier.py:classify_topics()`

**Как работает:**
1. `keyword_score()` — подсчёт совпадений с YAML-конфигом топиков
2. `match_count >= min_relevant (2)` → RELEVANT без LLM вызова
3. `match_count >= min_probably (1)` → вызов `llm_classify()` (uses `settings.ollama_model`, 7b)
4. LLM-ответ с `confidence >= 0.6` → RELEVANT
5. Иначе → PROBABLY_RELEVANT

**Проблема, которую решает:** экономия ресурсов — большинство статей фильтруются по ключевым словам без LLM.
CONFIRMED: `src/topics/classifier.py:109-123`

### 5.2 Two-model routing (SPEKTR)

**Где:** `config/settings.py:70-73`, `src/clustering/build_daily_clusters.py:762`, `src/forecasting/scenario.py:123-134`

**Routing logic:**
- `settings.ollama_model` (7b) → потоковые задачи: topic filter, relation classifier, cluster summary, NER, dedup, explainer
- `settings.ollama_merge_model` (14b) → качественные задачи: post-merge cluster dedup, сценарии, forecast cards, аналитические отчёты
- `HEAVY_MODEL = settings.ollama_merge_model or "qwen3.6:latest"` → дважды в сутки scheduled heavy analysis
- Fallback: если 14b (generator) падает с JSON-ошибкой → retry с 7b (`for attempt_model in (gen_model, settings.ollama_model)`)

CONFIRMED: `src/forecasting/scenario.py:134`, `src/forecasting/heavy_analysis.py:27`

### 5.3 GPU memory management / VRAM eviction (SPEKTR)

**Где:** `src/llm/model_manager.py`

**Как работает:**
1. `ensure_only(heavy_model)` → `unload_all_except(model)` → `POST /api/generate` с `keep_alive=0` на каждую лишнюю модель → polling `GET /api/ps` до исчезновения (4 попытки × 2 сек)
2. Перед heavy_analysis и retro вызов `ensure_only(HEAVY_MODEL)`, после — `unload_model(HEAVY_MODEL)`
3. Контроль: только одна модель в VRAM одновременно

**Проблема, которую решает:** две модели (7b + 14b) не помещаются в VRAM одновременно.
CONFIRMED: `src/llm/model_manager.py`, `src/forecasting/retro.py:195-206`

### 5.4 keep_alive для batched inference (SPEKTR)

**Где:** `src/llm/client.py:43,57-60`, `src/forecasting/scenario.py:139`, `src/forecasting/explainer.py:163`, `src/forecasting/cards.py:134`

**Как работает:** `keep_alive="20m"` держит тяжёлую модель в VRAM между вызовами в рамках одного batch-задания, избегая повторного cold load (~3 мин для qwen3.6).

**В `ollama-custom.service`:** `OLLAMA_KEEP_ALIVE=-1` — модель остаётся в памяти всегда (для быстрой модели).
CONFIRMED: `README.md`, `src/llm/client.py`

### 5.5 `asyncio.to_thread()` для блокирующих Ollama-вызовов (SPEKTR)

**Где:** `src/forecasting/scenario.py:135-141`, `src/argument_map/build.py:160-164`, `src/models/embeddings.py` (через `to_thread` в вызывающем коде)

**Как работает:** `await asyncio.to_thread(chat_json, ...)` — синхронный Ollama SDK вызов offload'ится в thread pool, не блокируя event loop.
CONFIRMED: `src/forecasting/scenario.py:135`, `src/argument_map/build.py:160`

### 5.6 Retry с экспоненциальным backoff (SPEKTR)

**Где:** `src/llm/client.py:26-33` — `@retry(tenacity)`, `wait_exponential(multiplier=0.4, min=0.4, max=3.0)`, `stop_after_attempt(3)`

**Retry conditions:** `TimeoutError`, `LlmClientError`, `ValueError` (JSON mismatch).
CONFIRMED: `src/llm/client.py:26-33`

### 5.7 json_repair fallback (SPEKTR)

**Где:** `src/llm/client.py:_loads()` — `json.loads` → на `JSONDecodeError` → `json_repair.repair_json()`

**Проблема:** большие модели иногда возвращают malformed JSON (trailing commas, unbalanced brackets).
CONFIRMED: `src/llm/client.py:76-83`

### 5.8 Persistent LLM Decision Cache (SPEKTR)

**Где:** `src/llm/decision_cache.py`, `src/temporal/relation_classifier.py`

**Как работает:** результаты LLM-вызовов кешируются в PostgreSQL (`llm_decision_cache` table) по hash промпта/контента. `relation_classifier` проверяет persistent cache перед вызовом LLM.
CONFIRMED: `src/llm/decision_cache.py`, `src/temporal/relation_classifier.py:76-91`

### 5.9 think=False для qwen3-series (оба проекта)

**Где:** SPEKTR: `src/llm/client.py:63-66`; Pugach: `services/doctrine/adapters/extraction/ollama_extractor.py:107`

**Проблема:** qwen3-series по умолчанию emit `<think>...</think>` перед ответом, что ломает strict JSON output.
CONFIRMED: `client.py:61`, `ollama_extractor.py:107`

### 5.10 Retry с backoff (Pugach Embedder)

**Где:** `services/doctrine/adapters/retrieval/embedder.py:MAX_ATTEMPTS=3`, `BACKOFF_SECONDS=[2,8]`, `RETRYABLE_STATUS={429,500,502,503,504}`
CONFIRMED: `embedder.py:35-104`

### НЕ НАЙДЕНО:
- streaming inference
- batching LLM requests (кроме embedding batching в обоих)
- parallel/concurrent LLM calls
- num_predict ограничение в Pugach extractor (только `num_ctx`)
- top_p, top_k параметры нигде не используются

---

## Part 6. Local LLM Integration

### SPEKTR — сценарии использования LLM

| Задача | Модель | Файл | Формат ответа |
|---|---|---|---|
| Topic classification fallback | 7b (`ollama_model`) | `src/topics/classifier.py:llm_classify()` | `{"relevant": bool, "topics": [...], "confidence": float}` |
| Relation type between clusters | 7b | `src/temporal/relation_classifier.py:_llm_relation()` | `{"relation_type": str, "confidence": float, "reason": str}` |
| Cluster summary (daily) | 7b | `src/clustering/build_daily_clusters.py:239,421` | свободный текст → title/summary |
| Post-merge cluster check | 14b (`ollama_merge_model`) | `src/clustering/build_daily_clusters.py:_llm_should_merge()` | `{"merge": bool, "reason": str}` |
| Scenario generation + critic | 14b (default), qwen3.6 (scheduled) | `src/forecasting/scenario.py:_gen_prompt()` | `{"scenarios": [{type, text, claims}]}` → critic: `{plausibility, evidence, ...}` |
| Forecast card justification | 14b | `src/forecasting/cards.py:133` | `{"justification": str, ...}` |
| Forecast explainer | 7b | `src/forecasting/explainer.py:143` | `{"explanation": str}` |
| Analytical report (markdown) | 14b | `src/reports/renderer.py:_llm_report()` | `{"markdown": str}` |
| Argument map conclusions | 7b | `src/argument_map/build.py:160` | JSON с nodes/edges |
| Retro graph LLM reranking | qwen3.6 | `src/forecasting/retro.py:121` | `[{"cluster_id": ..., "score": ...}]` |

**Обычный Python (без LLM):**
- Keyword scoring, SimHash dedup, cosine similarity scoring для cross-day links
- Bayesian evidence aggregation, multi-label model training (sklearn)
- Геокодинг, парсинг источников, нормализация

**Формирование промптов:** инлайн f-string в каждом модуле. System prompt задаётся через `system_prompt` параметр `chat_json()`. Контекст передаётся через JSON-сериализацию объектов cluster (title, summary, entities, topics).

**Обработка некорректных ответов:** `json_repair` → если всё равно не парсится → exception → `@retry` → 3 попытки → `LlmClientError`; в scenario engine — fallback на 7b модель.

### Pugach (DIS) — сценарии использования LLM

**Embeddings (основное использование Ollama):**
1. Трубопровод: `pipelines/build_retrieval_index.py` → `Embedder.embed(texts)` → батчи по 32 → `POST /v1/embeddings` → `qwen3-embedding:0.6b` → векторы 1024-dim
2. При запросе: `RetrievalService.retrieve()` → `embedder.embed_one(question)` → вектор запроса → `QdrantIndex.search()` или `EmbeddingIndex.search()`

**Generative LLM в DIS:**
- **Default (hosted OpenAI):** `extract_statements.py` с `DOCTRINE_LLM_PROVIDER=openai` — экстракция statements из документов (Sun Tzu, Clausewitz, RUSI reports и др.)
- **Offline альтернатива (Ollama):** `OllamaStatementExtractor` — вызов `POST /api/generate`, `format=json`, `temperature=0.0`, `num_ctx=6144`, `think=False`
- **Answering:** `RetrievalService.ask()` → retrieve top-K пассажей → LLM (hosted OpenAI) для composing ответа

**Граница Ollama/бизнес-логика:** Ollama — только transport. Parsing, validation, grounding правил — в `statement_parsing.py`. Результаты embedding — в Qdrant (или файловый индекс), не в LLM.

---

## Part 7. Embeddings

### SPEKTR

**Модель (текущая):** `Qwen3-Embedding-0.6B`
- Размерность: **1024**
- Pooling: `lasttoken` (via `trust_remote_code=True`)
- Нормализация: `normalize_embeddings=True`
- Prefix: `"passage: "` + `text[:512]`
- Batch size: 64
- GPU: `settings.embedding_gpu` (default GPU 2, отдельно от Ollama GPU 0,1)
- Загрузка: `SentenceTransformer(local_path, device=device, trust_remote_code=True)` — локальный путь из RAG Service

CONFIRMED: `src/models/embeddings.py`

**Модель (историческая):** `intfloat/multilingual-e5-large`
- Размерность: 1024 (та же — `no schema change` при переходе)
- Загрузка: `SentenceTransformer("intfloat/multilingual-e5-large")` без trust_remote_code

HISTORICAL: git diff `d2e3db0 src/models/embeddings.py`

**pgvector (PostgreSQL):**
- Columns: `Vector(1024)` на 3 таблицах: `DailyCluster.embedding`, `TemporalLink.anchor_embedding` (строка 139), + ещё одна (строка 387, 479)
- Используется для хранения embeddings отдельных статей и кластеров
- Similarity: Python-side cosine (не SQL `<=>` запросы — **нет** pgvector SQL queries в коде)

CONFIRMED: `src/db/models.py:139,387,479`

**Qdrant:**
- Коллекции: `daily_clusters`, `argument_nodes`
- Similarity: Cosine (`"distance": "Cosine"`)
- Используется для semantic search по дневным кластерам и argument map nodes
- Вектор размерность: 1024

CONFIRMED: `src/vector/qdrant_client.py:ensure_collection()`, `config/settings.py:qdrant_collection_*`

**Разделение pgvector/Qdrant в SPEKTR:**
- pgvector: хранение embeddings для каждой отдельной статьи и кластера (operational storage, clustering similarity)
- Qdrant: semantic search + retrieval по кластерам для cross-day linking и argument map

**Clustering similarity formula** (`src/clustering/similarity.py:cluster_similarity()`):
```
score = (cosine_embedding × 0.5) + (entity_jaccard × 0.3) + (topic_jaccard × 0.2)
```
CONFIRMED: `src/clustering/similarity.py:38-45`

**Temporal link scoring** (`src/temporal/link_scorer.py`):
```
w_embedding × embedding_score + w_entity × entity + w_topic × topic + w_track × track + w_transition × transition
```
Weights: 0.35, 0.25, 0.15, 0.15, 0.10 (configurable via settings)
CONFIRMED: `src/temporal/link_scorer.py:63-80`

---

### Pugach (DIS)

**Модель:** `qwen3-embedding:0.6b` (Ollama)
- Размерность: **1024** (не задана явно в коде — берётся из первого вектора)
- OpenAI-compatible API: `POST /v1/embeddings` → `{"model": "qwen3-embedding:0.6b", "input": [texts]}`
- Batch size: 32 (константа `BATCH_SIZE`)
- Timeout: 600 сек (CPU-aware)
- Retry: 3 попытки, backoff [2, 8] сек
- API-key: необязателен (локальный сервер не аутентифицирует)

CONFIRMED: `services/doctrine/adapters/retrieval/embedder.py`, `services/doctrine/config/settings.py`

**Qdrant (основной):**
- Collection: `doctrine_passages` (default)
- Порт: 6343 (нестандартный — на машине уже 6333 и 6340 для других проектов)
- Distance: `Cosine`
- Метаданные: `chunk_id`, `source_id`, `section_ref`, `text` в payload
- Filter: source-restricted search (`field_schema: "keyword"` индекс на `source_id`)
- Reserved point ID=0: хранит имя модели, которой был построен индекс (для mismatch detection)
- Уничтожение и пересоздание коллекции при смене модели

CONFIRMED: `services/doctrine/adapters/retrieval/qdrant_index.py`

**Файловый fallback (EmbeddingIndex):**
- JSONL-файл с header (count, model) + по одной строке на пассаж
- Загружается в память при старте API
- In-memory cosine similarity search
- MIN_SIMILARITY = 0.25 (ниже — пассаж не возвращается)
- Используется когда `QDRANT_URL` не задан

CONFIRMED: `services/doctrine/adapters/retrieval/embedding_index.py`, `services/doctrine/adapters/retrieval/answering.py:MIN_SIMILARITY`

**Различие SPEKTR vs Pugach в embedding-архитектуре:**

| Аспект | SPEKTR | Pugach DIS |
|---|---|---|
| Embedding provider | sentence-transformers (Python, local GPU) | Ollama (HTTP, `/v1/embeddings`) |
| Model loading | `SentenceTransformer(local_path)`, lru_cache | HTTP client, stateless |
| Размерность | 1024 | 1024 |
| Нормализация | `normalize_embeddings=True` | нет явного, зависит от модели |
| Primary storage | pgvector (per-item) + Qdrant (per-cluster) | Qdrant (passages) + file fallback |
| Similarity calc | Python-side cosine (для clustering) + Qdrant (для search) | Qdrant cosine (или in-memory) |
| Cross-language | multilingual model | явно указано как требование (RU/UK вопросы, EN корпус) |

---

## Part 8. Production Engineering

### SPEKTR

**Docker Compose:** 4 сервиса (postgres, qdrant, pgadmin, app). Ollama — вне Docker.
CONFIRMED: `docker-compose.yml`

**Health checks:**
- postgres: `pg_isready -U pipeline -d news_forecasting`
- qdrant: `curl -f http://localhost:6333/readyz`
- app: `python -c "urllib.request.urlopen('http://127.0.0.1:8060/').read()"`

CONFIRMED: `docker-compose.yml`

**Мониторинг Ollama:** `GET /api/ps` — проверка загруженных моделей в VRAM. CONFIRMED: `src/llm/model_manager.py:37`

**Logging:** `structlog` + `src/logging_utils.py` — структурные логи для каждого LLM-вызова (model, host, container type, prompt_hash, response_hash).
CONFIRMED: `src/llm/client.py:72-81`

**Volumes:** `./data/postgres`, `./data/qdrant`, `./data:/app/data` — bind mounts.

**GPU конфигурация:** embedding модель на GPU 2, Ollama (LLM) на GPU 0,1 — явное разделение во избежание конфликта VRAM.
CONFIRMED: `config/settings.py:61`, `.env.example:14-16`

**Retry/timeout:** tenacity в LLM client (3 attempts, exponential backoff). CONFIRMED: `src/llm/client.py`

**Persistent cache для LLM-решений:** PostgreSQL `llm_decision_cache` — deduplication LLM-вызовов. CONFIRMED: `src/llm/decision_cache.py`

**Cloudflare Tunnel:** `cloudflared` в compose + named tunnel через `TUNNEL_TOKEN`. CONFIRMED: `docker-compose.yml`

**Только реализованное (не предполагаемое):**
- ✅ GPU memory management с polling verification
- ✅ keep_alive управление
- ✅ Retry с exponential backoff
- ✅ json_repair fallback
- ✅ Persistent LLM decision cache
- ✅ asyncio.to_thread() для non-blocking inference
- ❌ GPU мониторинг (prometheus/grafana — не найдено)
- ❌ Request rate limiting к Ollama (не найдено)
- ❌ Circuit breaker (не найдено)

### Pugach (DIS)

**Docker Compose:** `doctrine`, `qdrant:v1.12.4` (пинned версия), `frontend`, `cloudflared`.
CONFIRMED: `docker-compose.yml`

**Нет health check на Ollama** в docker-compose — только проверка Qdrant.

**Embedding retry:** 3 attempts, backoff [2,8], retryable HTTP codes {429,500,502,503,504}.
CONFIRMED: `embedder.py`

**Mismatch detection:** имя модели хранится в Qdrant collection (point ID=0 payload). Запрос с вектором другой размерности → ошибка, не деградация.
CONFIRMED: `services/doctrine/adapters/retrieval/qdrant_index.py:MODEL_POINT_ID`

**Только реализованное:**
- ✅ Qdrant failsafe → file index fallback
- ✅ Retry + backoff для embeddings
- ✅ Model mismatch detection в Qdrant
- ✅ Source-filtered vector search
- ✅ Aggressive timeouts (600s embed, 1800s LLM)
- ❌ Health check на Ollama embedding service (не найдено)
- ❌ Rate limiting, circuit breaker (не найдено)

---

## Part 9. Project Evolution

| Аспект | SPEKTR | Pugach DIS |
|---|---|---|
| **Generative LLM** | 2 Ollama-модели (7b fast + 14b heavy) + qwen3.6 scheduled | Не default; default = hosted OpenAI; Ollama — offline альтернатива |
| **Embedding** | sentence-transformers, local GPU path | Ollama `/v1/embeddings`, HTTP client, никакой GPU на embedding |
| **HTTP client для Ollama** | Python SDK `ollama>=0.4` | stdlib `urllib` (zero runtime dependencies) |
| **Generative endpoint** | `/api/chat` (SDK abstraction) | `/api/generate` (direct) |
| **Embedding endpoint** | N/A (sentence-transformers, не Ollama) | `/v1/embeddings` (OpenAI-compatible) |
| **Vector storage** | pgvector (per-item) + Qdrant (per-cluster) | Qdrant (passages) + JSONL file fallback |
| **Model routing** | VRAM-aware, explicit ensure_only()/unload_model() | Нет (только embeddings, нет shared VRAM) |
| **LLM caching** | PostgreSQL decision cache | Нет |
| **Retry strategy** | tenacity на LLM client | ручной retry loop в Embedder |
| **GPU** | 3 GPU (0,1 — Ollama, 2 — embedding) | Нет GPU на embedding (CPU Ollama) |
| **Architecture style** | Monolith с модулями | Независимо деплоящиеся микросервисы |
| **Corpus language** | multilingual (UK/RU/EN/+35 langs) | English-only (пилот); cross-language embedding (EN corpus + RU/UK queries) |

**Ключевые решения при переходе:**
1. Embedding вынесен из Python-процесса в Ollama HTTP endpoint (dependency isolation, container-friendly)
2. Отказ от SDK в пользу stdlib (нулевые runtime зависимости в `requirements.txt`)
3. Явное разделение generative LLM vs embedding LLM через разные endpoints
4. File index как fallback до Qdrant (staged storage per §13 архитектурного документа)
5. VRAM management больше не нужен — модели не конкурируют

---

## Part 10. Interview Preparation

### Вопросы и подтверждение опыта

**Q1: Как вы обеспечивали, что тяжёлая модель не конкурирует с быстрой за VRAM?**
> `model_manager.py:ensure_only()` — polling `/api/ps` до подтверждения выгрузки, 4 ретрая × 2 сек. Используется перед каждым scheduled heavy-analysis.
> Evidence: `src/llm/model_manager.py`, `src/forecasting/retro.py:195-206`

**Q2: Как работал keyword-first классификатор с LLM fallback?**
> YAML-конфиг топиков → подсчёт совпадений → 3 уровня: RELEVANT (≥2 матчей, без LLM), PROBABLY_RELEVANT (1 матч, LLM-подтверждение если confidence≥0.6), NOT_RELEVANT.
> Evidence: `src/topics/classifier.py:109-123`

**Q3: Почему вы перешли с intfloat/multilingual-e5-large на Qwen3-Embedding-0.6B?**
> Та же 1024-dim (no schema migration), но лучшее cross-lingual покрытие (UK+RU+EN корпус). Путь к локальной копии из RAG Service другого проекта.
> Evidence: `src/models/embeddings.py`, git commit `d2e3db0`

**Q4: Как Pugach DIS достигает Ollama из Docker-контейнера?**
> `extra_hosts: host.docker.internal:host-gateway` в docker-compose, `DOCTRINE_EMBED_BASE_URL=http://host.docker.internal:11434/v1`.
> Evidence: `docker-compose.yml`

**Q5: Почему SPEKTR использует нестандартный порт Ollama (5000, не 11434)?**
> Ollama запускалась как `ollama-custom` systemd сервис с `OLLAMA_HOST=0.0.0.0:5000` — вероятно, для co-существования с другим Ollama-инстансом или для изоляции.
> Evidence: `README.md` раздел "Ollama", `config/settings.py:70`

**Q6: Как вы решали проблему malformed JSON от LLM?**
> `json_repair` library в `_loads()` — fallback после `json.JSONDecodeError`. Плюс `think=False` для qwen3-series чтобы убрать `<think>` блоки.
> Evidence: `src/llm/client.py:76-83`

**Q7: Почему в Pugach вы выбрали stdlib urllib вместо httpx или ollama SDK?**
> Zero runtime dependencies — `requirements.txt` содержит только pydantic, fastapi, uvicorn. Три endpoint'а суммарно не требуют HTTP-клиента.
> Evidence: `services/doctrine/requirements.txt`, `services/doctrine/adapters/retrieval/embedder.py:15`

**Q8: Как устроен file fallback в Pugach при недоступности Qdrant?**
> `EmbeddingIndex` — JSONL файл с header (count, model) + пассажи. Загружается при старте, in-memory cosine search. Qdrant не является source of truth — rebuilding в любой момент.
> Evidence: `services/doctrine/adapters/retrieval/embedding_index.py`, `services/doctrine/adapters/retrieval/answering.py`

**Q9: Как вы предотвращали quiet degradation при смене embedding-модели?**
> В Pugach: имя модели записывается в Qdrant (point ID=0 payload). При поиске `index.model` читается и логируется — mismatch виден сразу. В SPEKTR: `d2e3db0` добавил `scripts/reembed_all.py` для одноразового re-embed существующих items при смене модели.
> Evidence: `services/doctrine/adapters/retrieval/qdrant_index.py:MODEL_POINT_ID`, git commit `d2e3db0`

**Q10: Как была устроена эволюция моделей в SPEKTR?**
> `qwen2.5:32b` (MVP, без GPU → 2-3 мин) → `mistral:7b` (рефактор) → `qwen2.5:7b` (замена mistral) + `qwen2.5:14b` (merge_model) → `qwen3.6` (scheduled heavy). Параллельно: `multilingual-e5-large` → `Qwen3-Embedding-0.6B` (тот же 1024-dim).
> Evidence: git history commits `67dfc01`, `bd62f70`, `6c1eabb`, `d2e3db0`, `fea67c3`

**Q11: Как устроен механизм keep_alive?**
> `keep_alive="20m"` в `chat_json()` — модель держится в VRAM 20 минут после последнего вызова, избегая cold load между вызовами в рамках одного batch. `keep_alive=0` в `unload_model()` — немедленная выгрузка. `OLLAMA_KEEP_ALIVE=-1` в systemd сервисе — постоянная резидентность.
> Evidence: `src/llm/client.py:57-60`, `src/llm/model_manager.py:52`, `README.md`

**Q12: Как structured JSON output достигался в обоих проектах?**
> SPEKTR: `format="json"` в ollama.Client.chat() + `_extract_json_container()` parsing + `json_repair` fallback. Pugach: `format="json"` в POST `/api/generate` + `parse_json_object()` из `statement_parsing.py`.
> Evidence: `src/llm/client.py:50`, `services/doctrine/adapters/extraction/ollama_extractor.py:104`

---

## Part 11. Unknowns and Verification Required

1. **OLLAMA_MERGE_MODEL значение в production:** текущий `.env` не содержит `OLLAMA_MERGE_MODEL` — означает ли это, что 14b не использовался активно, или значение просто не попало в .env при backup? Код подтверждает использование (`ollama_merge_model or ollama_model` → fallback на 7b), но фактическое значение в рабочем .env неизвестно.

2. **qwen3.6 — точное имя модели:** в коде используется `"qwen3.6:latest"` как default если `ollama_merge_model` не задан. Существует ли `qwen3.6` как реальное имя Ollama-модели или это внутреннее именование? Вероятно, имеется в виду `qwen2.5:14b` или другая версия — требует проверки через `ollama list`.

3. **intfloat/multilingual-e5-large размерность:** код `setup_models.py` всё ещё скачивает эту модель, хотя `embeddings.py` уже переключён на Qwen3. Это stale скрипт (не обновлён после `d2e3db0`).

4. **Pugach: DOCTRINE_LLM_MODEL значение:** `settings.llm_model` намеренно `None` по умолчанию — конкретное имя Ollama-модели, которое использовалось при offline runs, не зафиксировано в коде. `pipelines/extract_statements.py:37` упоминает `llama3.1` как пример, но это только комментарий.

5. **Pugach: был ли qwen3-embedding:0.6b реально запущен на CPU или GPU?** Docker-compose не задаёт GPU для doctrine, а `DOCTRINE_EMBED_TIMEOUT=600` указывает на CPU-only инстанс. Но сервис `ollama-custom` на SPEKTR-машине с GPU мог использоваться для Pugach — не подтверждено.

6. **open_promin/mooving_pugach:** это отдельный проект (Ontology Intelligence Platform spec), не связанный с `militar/mooving_pugach`. Содержит только документацию.
