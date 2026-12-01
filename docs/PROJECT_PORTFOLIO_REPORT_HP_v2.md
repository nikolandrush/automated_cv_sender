# PROJECT PORTFOLIO REPORT HP v2

**Версия:** 2.0 (selective technical verification completed for priority projects)  
**Дата:** 2026-11-30  
**Машина:** HP, workspace `/home/nik/work`  
**Назначение:** техническая документация реальной реализации проектов по исходному коду. Не CV, не interview knowledge base, не пересказ старых отчётов.  
**Режим:** read-only. Исходный код, тесты, конфигурации, миграции и данные не изменялись.  
**Секреты:** `.env`, токены, пароли, приватные ключи и credentials не читались и не включаются.

---

## Как читать документ

### Легенда доказательности

| Метка | Значение |
|---|---|
| `CODE VERIFIED` | Подтверждено исходным кодом; указаны файл/класс/функция. |
| `CONFIG VERIFIED` | Подтверждено конфигурацией, миграцией, dependency-файлом. |
| `TEST VERIFIED` | Подтверждено тестом или фактическим запуском. |
| `DOC VERIFIED` | Подтверждено документацией проекта. |
| `USER CONFIRMED` | Известно со слов пользователя. |
| `INFERRED` | Логический вывод, прямо не зафиксированный. |
| `NOT VERIFIED` | Проверить не удалось. |

### Принципы

- Основной источник — код. Старые отчёты используются только для инвентаризации и сопоставления.
- Наличие зависимости не равно её использованию.
- Наличие кода не равно production-эксплуатации.
- Реализованное, экспериментальное, legacy и запланированное разделяются явно.
- Для военных проектов описываются архитектура, алгоритмы и инженерные решения; реальные позывные, частоты, координаты, маршруты, подразделения и содержание перехватов не раскрываются.

---

## Содержание

- [0. Инвентаризация окружения](#0-инвентаризация-окружения)
- [1. Commercial Experience — ExpoPlatform](#1-commercial-experience--expo平台)
  - 1.1 AI Event Assistant
  - 1.2 Recommendation Service
  - 1.3 RAG Service
- [2. Commercial Experience — SoftTeco](#2-commercial-experience--softteco)
- [3. Personal AI Products](#3-personal-ai-products)
  - 3.1 MYKOLA AI
  - 3.2 AI Creative Evaluator
  - 3.3 JobPlace Analytic
  - 3.4 JobPlace Workspace Platform
  - 3.5 RadarTerra
  - 3.6 DevLink / Remote Access Control Center
  - 3.7 ErikFreight
  - 3.8 Crypto-Chat Prototype
- [4. Government / Public Sector — Cyber Police](#4-government--public-sector--cyber-police)
- [5. Militar](#5-militar)
  - 5.1 SPEKTR News Forecasting
  - 5.2 Radio Embedding Factory
  - 5.3 Delivery EDA / Forecast
  - 5.4 static-moov
  - 5.5 News Analyzer (OSINT)
  - 5.6 Gurnalu Secure Storage
  - 5.7 Mooving Pugach
  - 5.8 Radio Embedding Encoder
  - 5.9 Future War Simulator
- [6. Дополнительно доступные репозитории](#6-дополнительно-доступные-репозитории)
  - 6.1 SignalFlow
  - 6.2 Food Inventory Matching
- [7. Cross-project технический обзор](#7-cross-project-технический-обзор)
- [8. Self-Hosted LLM Engineering](#8-self-hosted-llm-engineering)
- [9. Неподтверждённые факты](#9-неподтверждённые-факты)
- [10. Покрытие репозиториев](#10-покрытие-репозиториев)

---

## 0. Инвентаризация окружения

### 0.1 Рабочий каталог и исторические документы

| Объект | Путь | Состояние |
|---|---|---|
| Workspace | `/home/nik/work` | доступен |
| Исходный отчёт | `/home/nik/work/PROJECT_PORTFOLIO_REPORT_HP.md` | доступен, не изменялся |
| Master portfolio | `/home/nik/work/MASTER_PROJECT_PORTFOLIO.md` | доступен, не изменялся |
| Interview KB | `/home/nik/work/AI_ENGINEERING_INTERVIEW_KNOWLEDGE_BASE_v1.md` | доступен, не изменялся |
| SPEKTR/Pugach audit | `/home/nik/work/SPEKTR_PUGACH_OLLAMA_TECHNICAL_AUDIT.md` | доступен, не изменялся |
| Final technical review | `/home/nik/work/PORTFOLIO_FINAL_TECHNICAL_REVIEW.md` | доступен, не изменялся |

### 0.2 Инвентаризация репозиториев

| # | Проект | Путь на HP | Git | Код доступен | План |
|---|---|---|---|---|---|
| 1 | AI Event Assistant | `expoplatform/ai-event-assistant` | 90 коммитов | да | deep |
| 2 | Recommendation Service | `expoplatform/recommendation-service` | 143 | да | deep |
| 3 | RAG Service | `expoplatform/ExpoAssistant/rag-service` | 242 | да | deep |
| 4 | Court Transcript Classification | Dell: `_softeco/legal_project_classification` | — | **нет** | doc-only |
| 5 | Insurance RAG Bot | Dell | — | **нет** | doc-only |
| 6 | Logistics RAG Bot | Dell | — | **нет** | doc-only |
| 7 | Image QC Toolkit | Dell | — | **нет** | doc-only |
| 8 | HR Bot on spaCy | Dell | — | **нет** | doc-only |
| 9 | Tax-Law Corpus Prep | Dell | — | **нет** | doc-only |
| 10 | Partner Directory Scraper | Dell | — | **нет** | doc-only |
| 11 | MYKOLA AI | `my/garvis_mykola/mykola` | 10 | да | overview |
| 12 | AI Creative Evaluator | `my/ai-creative-evaluator-main` | нет | да | overview |
| 13 | JobPlace Analytic | `my/jobplace/job_place` | 218 | да | deep |
| 14 | JobPlace Workspace Platform | `my/jobplace/jobplace_workspace_platform` | 62 | да | overview |
| 15 | RadarTerra | `my/тест/А2А, мсп` | 49 | да | overview |
| 16 | DevLink | `my/devlink` | нет | да | overview |
| 17 | Remote Access Control Center | `my/remote_access` | empty repo | да | overview |
| 18 | ErikFreight | `my/тест/Eric_logistik` | empty repo | да | overview |
| 19 | Crypto-Chat Prototype | не найден на HP | — | **нет** | doc-only |
| 20 | Telegram Corpus Analysis | Dell | — | **нет** | doc-only |
| 21 | Prozorro Scraper | Dell | — | **нет** | doc-only |
| 22 | CSV → Elasticsearch | Dell | — | **нет** | doc-only |
| 23 | Drone Research | Dell | — | **нет** | doc-only |
| 24 | SPEKTR News Forecasting | `my/jobplace/news_forecast/docker_volumes/news_forecasting` | 141 | да | deep |
| 25 | Radio Embedding Factory | `my/militar/radio-embedding-factory` | 1 | да | deep |
| 26 | Delivery EDA / Forecast | `my/militar/EDA` | нет | да | overview |
| 27 | static-moov | `my/militar/static-moov` | 6 | да | deep |
| 28 | News Analyzer (OSINT) | `news_analizer` | нет | да | overview |
| 29 | Gurnalu Secure Storage | `my/militar/gurnalu` | нет | да | overview |
| 30 | Mooving Pugach | `my/militar/mooving_pugach` | 187 | да | deep |
| 31 | Radio Embedding Encoder | `my/militar/profanity_fuck` | нет | да | deep |
| 32 | Future War Simulator | `my/militar/env_war/UnityProject` | 17 | да | overview |
| 33 | SignalFlow (new) | `my/SignalFlow` | 9 | да | overview/deep |
| 34 | Food Inventory Matching (excluded from master) | `my/тз/food-inventory-task` | нет | да | note |

### 0.3 Дубли и связанные каталоги

- `expoplatform/ai-event-assistant/recommendation-service` — вложенная копия/сабмодуль Recommendation Service; канонический анализ ведётся по `expoplatform/recommendation-service`.
- `expoplatform/for_testing/recommendation-service` — тестовая копия; не самостоятельный проект.
- `my/remote-dev` — рабочая копия DevLink-модуля; README совпадает с `my/devlink`. Портфельная позиция одна.
- `my/open_promin/mooving_pugach` — копия спецификации, не канонический код.
- `my/militar/миллитар/static-moov` — частичный дубликат frontend; канонический `my/militar/static-moov`.
- `my/militar/_archive/чат` — архив v1 static-moov.
- `my/open_promin/ai-event-assistant`, `my/open_promin/rag-service`, `my/open_promin/tg` — исследовательские/референсные копии, не самостоятельные продукты.

### 0.4 Проекты, недоступные на HP

SoftTeco (7 проектов), Crypto-Chat, Cyber Police (4 проекта) присутствуют только в исторических документах Dell. Их реализация не проверялась; в отчёте они отмечены как `NOT VERIFIED`, без выдуманных деталей.

---

## Research Status / Checkpoint

## Техническая выборочная верификация — checkpoint 1

| Проект | Проверенные файлы | Что проверено | Результат |
|---|---|---|---|
| AI Event Assistant | `graph/build.py` (`build_graph`, `Checkpointer`); `graph/nodes/orchestrate.py` (`classify_node`, `route_node`); `db/pool.py` (`PoolRegistry`); `recommender/transport.py` (`BrokerConnection`); `sql/builder.py` (`build`) | LangGraph-граф и ветвление; возобновление pending intents; PostgreSQL checkpoint lifecycle; per-tenant pool single-flight/LRU/idle TTL/global budget; AMQP TLS/passive queue checks; SQL scope, relevance ordering и limit clamp | CODE VERIFIED; ряд deployment/production утверждений остаётся DOC/USER-only |
| Recommendation Service | `app/core/scoring_engine.py` (`ScoringEngine`); `app/services/recommender.py` (`recommend`, `_get_feature_store`); `app/services/postprocessor.py` (`apply_all`, `apply_strict_matching`); `app/models/feature_store.py` (`ScoringParameters`) | Реальная формула distance sensitivity, exact-match bonus, weighted aggregation, precision penalty и scaling; feature-store sync; strict matching по parent-группам; порядок pipeline | CODE VERIFIED; отдельные claims о Conductor и production-инфраструктуре не проверялись |
| RAG Service | `retrieval_service/retrieval/searcher.py`; `retrieval_service/retrieval/reranker.py`; `retrieval_service/api/routes.py`; `generation_service/core/retrieval_client.py`; `ingestion_pipeline/knowledge_pipeline/chunker/hierarchical_chunker.py`; `ingestion_pipeline/database/ingestion_lock.py` | hybrid dense+sparse retrieval, chunk deduplication, CrossEncoder reranking, threshold/access handling, query expansion fallback, hierarchical chunks, lease lock | CODE VERIFIED; фактическая production-нагрузка не запускалась |
| SPEKTR | `src/topics/classifier.py`; `src/llm/model_manager.py`; `src/models/embeddings.py`; `src/clustering/similarity.py` | keyword-first cascade, LLM fallback threshold, VRAM eviction/verification, embedding device/model, clustering score formula | CODE VERIFIED; scheduled/production execution не запускалась |
| Mooving Pugach / DIS | `services/doctrine/config/settings.py`; `services/doctrine/adapters/extraction/__init__.py`; `services/doctrine/domain_engines/doctrine/semantic_grouping.py`; `services/doctrine/tests/test_retrieval.py` | provider routing, local/hosted distinction, embedding model metadata/mismatch safeguards, retrieval invariants | CODE VERIFIED; MapForge проверен только по audit scope |
| static-moov | `src/radio_analytics/build.py`; `src/radio_analytics/comm_graph.py`; `src/radio_intercepts/speaker/router.py`; invariant tests | artifact rebuild order, frozen registry/provenance boundary, communication analytics, local inference boundary | CODE VERIFIED; tests не запускались |
| Radio Embedding Factory | `units/build.py`; `input/canonical_reader.py`; `pairs/split.py`; `tests/test_project_boundary.py` | canonical contract input, contextual unit construction, no-turn preservation, project boundary | CODE VERIFIED; tests не запускались |
| Radio Embedding Encoder | `models/load.py`; `train/losses.py`; `eval/evaluate.py`; experiment metadata | normalized embedding/search interface, selectable training losses, evaluation artifact separation | CODE VERIFIED/CONFIG VERIFIED |
| JobPlace Analytic | `config/db_router.py` и доступный `_reference` код | read-only isolation boundary for external news DB; forecasting code under `_reference` treated as related/reference, not current JobPlace implementation | CODE VERIFIED; current analytics implementation not fully re-audited |

### AI Event Assistant — проверенные детали

- `build_graph()` строит цикл `classify → route → tool`, возвращая управление в `route` до исчерпания списка intents; переход в `format` происходит при пустом результате классификации или после завершения tool-шага. Это подтверждает bounded multi-intent orchestration, но не доказывает сам факт production-использования. **CODE VERIFIED** (`graph/build.py:28–65`).
- `classify_node()` не классифицирует сообщение заново, если в состоянии есть незавершённый `pending` chain: он восстанавливает сохранённые intents. Ошибки `IntentUnreadable` и `IntentInvalid` превращаются в fallback/clarification result, а не выбрасываются наружу. **CODE VERIFIED** (`graph/nodes/orchestrate.py:77–127`).
- PostgreSQL checkpointing действительно является опциональным: `Checkpointer.start()` при отсутствии DSN возвращает `None` и явно предупреждает, что `last_turn` и `pending` не переживут следующий turn; при наличии DSN создаётся долгоживущий `AsyncPostgresSaver` и вызывается `setup()`. Поэтому формулировку следует читать как реализованный механизм с конфигурационной оговоркой. **CODE VERIFIED/CONFIG VERIFIED** (`graph/build.py:68–108`).
- `PoolRegistry` реализует single-flight на имя БД, LRU eviction по числу пулов и глобальному бюджету зарезервированных соединений, а также idle TTL. Пулы создаются через `asyncpg.create_pool` с `min_size`, `max_size` и `command_timeout` из настроек. **CODE VERIFIED** (`db/pool.py:43–163`).
- AMQP слой использует `aio_pika.connect_robust` с TLS-контекстом, timeout и `happy_eyeballs_delay`; очереди проверяются passive declare, чтобы опечатка не создала новую очередь молча. **CODE VERIFIED** (`recommender/transport.py:161–245`).
- SQL builder всегда добавляет `id`, ограничивает выборку `allowed_ids`, при `sort=RELEVANCE` использует `array_position(scope, id)` до `LIMIT`, а `limit` зажимается в диапазон entity registry. **CODE VERIFIED** (`sql/builder.py:406–465`, `478–489`).

### Recommendation Service — проверенные детали

- Формула базовой близости в `ScoringEngine.apply_distance_sensitivity`: `1 / (1 + distance × distance_sensitivity)`; при sensitivity=0 применяется бинарный `distance_threshold`. Для distance=0 применяется multiplicative `exact_match_bonus`. **CODE VERIFIED** (`app/core/scoring_engine.py:109–158`).
- Для каждой пользовательской категории выбирается ближайшая категория кандидата; полученные scores агрегируются как `mean`, `weighted_mean` или `max`. В weighted mean веса равны `coverage_weight ** i`. Затем применяется precision factor `1 + precision_penalty × (candidate_count − matched_count) / candidate_count`, после чего результат масштабируется выбранным `scoring_method`. Пустые категории дают score 0. **CODE VERIFIED** (`app/core/scoring_engine.py:160–220`, `calculate_batch`, `_calculate_single`).
- Важная граница реализации: batch-функция выбирает первую найденную колонку из `account_id`, `id`, `product_id` и первую из `interest_category_ids`, `activity_category_ids`, `category_ids`; это не универсальная схема, а convention-based dispatch. **CODE VERIFIED** (`app/core/scoring_engine.py:245–330`).
- Pipeline сервиса: feature store load/sync → extraction user data → recommendations per requested entity type → merge/rank → response. При sync-needed сервис повторно получает store после синхронизации. **CODE VERIFIED** (`app/services/recommender.py:72–218`).
- `apply_strict_matching()` — не мягкий штраф: strict-категории пользователя группируются по parent ID, и кандидат получает score 0, если не покрывает хотя бы одну категорию в каждой группе. `apply_all()` запускает этот шаг перед custom filters, score adjustments и diversity rules; последние три механизма в просмотренном файле обозначены как placeholder и здесь не считаются реализованными алгоритмами. **CODE VERIFIED** (`app/services/postprocessor.py:38–154`).

### RAG Service — проверенные детали

- Retrieval path разделён на dense и sparse Qdrant search: query embeddings генерируются один раз, затем выполняются оба поиска, результаты объединяются по chunk ID с сохранением максимального score и дополнительно deduplicate parent/child. **CODE VERIFIED** (`retrieval_service/retrieval/searcher.py:60–113`, `245–280`).
- Reranking выполняется отдельным `CrossEncoder` с `local_files_only=True`; logits преобразуются через `sigmoid`, результаты сортируются по reranker score и обрезаются до `top_k`. Primary и secondary коллекции rerank-ятся раздельно, поэтому общий top-k между ними не вычисляется. **CODE VERIFIED** (`retrieval_service/retrieval/reranker.py:1–105`).
- API-порядок: embed query → primary search → параллельный поиск дополнительных коллекций → trim secondary candidates → отдельный rerank → threshold filter → defense-in-depth фильтрация `internal_only` для external caller → parent-context enrichment. Дополнительные коллекции не считаются всегда включёнными: это зависит от конфигурации. **CODE VERIFIED/CONFIG VERIFIED** (`retrieval_service/api/routes.py:210–335`).
- Generation client имеет fallback при пустом ответе: LLM query expansion, параллельные запросы по вариантам, дедупликация по URL и затем повторный запрос с relaxed threshold. Это orchestration-level fallback, а не замена retrieval reranker. **CODE VERIFIED** (`generation_service/core/retrieval_client.py:85–168`, `256–266`).
- Ingestion создаёт parent/child chunks: крупные страницы режутся по H2/H3-секциям, child chunks строятся из элементов секции и мелкие соседние куски объединяются; индексатор отправляет dense и sparse vectors вместе с `parent_id`, version и current flags. **CODE VERIFIED** (`ingestion_pipeline/knowledge_pipeline/chunker/hierarchical_chunker.py:33–66`, `158–259`; `ingestion_pipeline/knowledge_pipeline/indexer/batch_indexer.py:160–227`).
- DynamoDB lock — lease-based single-run guard: acquire использует conditional write, heartbeat продлевает lease только для владельца, release удаляет запись только при совпадении owner. Защита от зависшего процесса обеспечивается истечением lease, а не только cleanup. **CODE VERIFIED** (`ingestion_pipeline/database/ingestion_lock.py:74–149`).

### SPEKTR — выборочная сверка специализированного аудита

- Topic classification действительно cascade-based: keyword count берётся из YAML-конфига; при достижении `min_relevant` возвращается `RELEVANT` без LLM, при промежуточном результате вызывается LLM и принимается только при `relevant=true` и confidence ≥ 0.6; иначе результат остаётся `PROBABLY_RELEVANT`. **CODE VERIFIED/CONFIG VERIFIED** (`src/topics/classifier.py:39–113`).
- VRAM manager реализует не просто unload request: `ensure_only()` выгружает все модели кроме целевой, повторно проверяет `/api/ps`, повторяет eviction для stale models и логирует GPU contention, если модель осталась. **CODE VERIFIED** (`src/llm/model_manager.py:23–91`).
- Embedding path использует локальный Qwen3-Embedding-0.6B, нормализует векторы и выбирает `cuda:{embedding_gpu}` при доступности нужного индекса, иначе fallback на `cuda:0`/CPU. **CODE VERIFIED** (`src/models/embeddings.py:1–54`).
- Для clustering `same_hash` и `same_canonical_url` дают score 1.0; иначе итог — `0.5 * normalized cosine embedding + 0.3 * entity Jaccard + 0.2 * topic Jaccard`. Это подтверждает формулу, но не подтверждает конкретный runtime threshold без чтения вызывающей конфигурации. **CODE VERIFIED** (`src/clustering/similarity.py:7–52`).

### Mooving Pugach / DIS — выборочная сверка

- Provider routing разделяет `openai` как default и `ollama` как explicit offline path; неизвестное имя провайдера вызывает `ValueError`, то есть fallback между провайдерами не происходит молча. **CODE VERIFIED** (`services/doctrine/adapters/extraction/__init__.py:23–50`).
- Конфигурация фиксирует embedding model name и base URL, а semantic grouping проверяет размерность/совместимость векторов и сообщает о вероятном смешении моделей; это подтверждает model-mismatch safeguards. **CODE VERIFIED/CONFIG VERIFIED** (`services/doctrine/config/settings.py:13–81`; `domain_engines/doctrine/semantic_grouping.py:108–195`).
- Retrieval tests подтверждают отдельные инварианты: пустой/нулевой вектор не даёт результатов, mismatch passages/vectors отклоняется, source filtering применяется внутри поиска, а ограничение `max_per_lineage` отделено от обычного `limit`. Это TEST VERIFIED по чтению тестов; сами тесты в этой проверке не запускались. **TEST VERIFIED (read-only evidence, not executed)** (`services/doctrine/tests/test_retrieval.py`).

### Другие приоритетные проекты — выборочная сверка

- `static-moov`: `rebuild()` явно задаёт порядок построения артефактов — canonical/frozen callsign registry → scenes/entities → frequency groups → communication graph/groups → memberships/plays → report/invariants — и копирует только выбранные JSON-артефакты во frontend. Это подтверждает provenance-oriented offline build pipeline; cloud/production claims не проверялись. **CODE VERIFIED** (`src/radio_analytics/build.py:1–75`).
- `Radio Embedding Factory`: `build_units()` читает versioned canonical contract, не импортирует Project 2 и не выбрасывает эпизоды без turns: для них сохраняется `parse_status=no_turns_detected`; обычные turns получают raw/clean/normalized text, speaker attribution и bounded context. **CODE VERIFIED** (`src/radio_embedding_factory/units/build.py:1–145`).
- `Radio Embedding Encoder`: `RadioEmbedder` задаёт единый интерфейс `embed/embed_batch/similarity/search/encode_pairs`, нормализует sentence-transformer embeddings и использует dot product для similarity/search. Обучение допускает MultipleNegativesRanking, Triplet, Contrastive и Softmax losses; наличие experiment metadata не доказывает повторный запуск обучения на HP. **CODE VERIFIED/CONFIG VERIFIED** (`src/radio_embedding/models/load.py`; `train/losses.py`; `eval/evaluate.py`).
- `JobPlace Analytic`: доступный текущий код явно блокирует записи и миграции в `news_readonly` DB и запрещает cross-database relations. Каталог `_reference/pugach` содержит forecasting implementation, но в этой выборке он не считался текущим production JobPlace кодом. **CODE VERIFIED** (`config/db_router.py:1–45`; `_reference` — `NOT VERIFIED as current`).

| Проект | Статус | Что проверено |
|---|---|---|
| Инвентаризация | completed | пути, git, доступность |
| AI Event Assistant | completed (selective) | graph, checkpoint fallback, pool budget, AMQP transport, SQL builder |
| Recommendation Service | completed (selective) | scoring formula, feature-store sync, strict matching, pipeline |
| RAG Service | completed (selective) | hybrid retrieval, reranking, fallback, chunking, ingestion lock |
| SPEKTR | completed (selective) | cascade classification, VRAM manager, embeddings, clustering formula |
| Mooving Pugach | completed (selective) | provider routing, DIS embedding safeguards, retrieval invariants; MapForge not full-audited |
| static-moov | completed (selective) | rebuild pipeline, provenance/registry boundary, analytics artifact flow |
| Radio Embedding Factory | completed (selective) | canonical input, contextual units, preservation of unresolved/no-turn cases |
| Radio Embedding Encoder | completed (selective) | normalized embedding API, training-loss choices, evaluation artifacts |
| JobPlace Analytic | completed (limited) | read-only DB router; current forecasting code not fully verified |
| Остальные | pending | — |

*Обновляется после каждого завершённого раздела.*

## Итог текущей верификации

- По коду выборочно проверены 10 доступных проектов: AI Event Assistant, Recommendation Service, RAG Service, SPEKTR, Mooving Pugach/DIS, static-moov, Radio Embedding Factory, Radio Embedding Encoder, JobPlace Analytic и инвентаризация окружения.
- Непроверенными по коду остались остальные доступные репозитории из инвентаризации: MYKOLA AI, AI Creative Evaluator, JobPlace Workspace Platform, RadarTerra, DevLink, Remote Access Control Center, ErikFreight, Delivery EDA / Forecast, News Analyzer, Gurnalu Secure Storage, Future War Simulator, SignalFlow и Food Inventory Matching. SoftTeco, Cyber Police, Crypto-Chat и Dell-only проекты остаются `NOT VERIFIED`/`DOC VERIFIED`.
- Наиболее существенные уточнения: checkpointing AI Event Assistant зависит от DSN; Recommendation postprocessor содержит placeholder-ветки; RAG reranks primary/secondary отдельно; SPEKTR clustering использует точную формулу 0.5/0.3/0.2; JobPlace `_reference/pugach` не принят за текущую реализацию без дополнительной проверки.
- Тесты в этой сессии не запускались. Утверждения о production deployment, фактической нагрузке и расписании отмечены как DOC/USER-only либо `NOT VERIFIED`, если их нельзя установить по просмотренным файлам.
- Старые отчёты и исходные репозитории не изменялись; изменён только `PROJECT_PORTFOLIO_REPORT_HP_v2.md`.
