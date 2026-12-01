# Portfolio Review Brief

Технический аудит отчёта `PROJECT_PORTFOLIO_REPORT_HP.md` (22 проекта). Дата: 2026-11-24.

**Рамки.** Основной источник — сам отчёт. Исходники открывались только для точечной проверки противоречий. Приложения, тесты и миграции не запускались, зависимости не устанавливались, проекты не изменялись.

**Подтверждённые вводные, учтённые в аудите:**

- `Nik`, `Mykola Andrushok`, `Николай Андрушок` — один человек. Вопрос о единстве аккаунтов снят.
- AI/ML-направление всех 22 проектов — зона ответственности и технического контроля кандидата.
- Количество коммитов и авторство отдельных файлов не используются для оценки роли и не должны использоваться в основном отчёте.
- `jobplace.com.ua` — общий хостинг для разных проектов, а не доказательство того, что это один продукт.

---

## 1. Главные выводы

1. **Отчёт в целом точен по фактам, но содержит несколько устаревших утверждений**, главное из которых — статус AI Event Assistant: README проекта отстаёт от фактического состояния кода и операционного лога.
2. **Есть одно существенное завышение готовности** — Radio Embedding Factory: обучение и benchmark в этом проекте не реализованы, хотя отчёт описывает их как «optional-режим» и «fine-tuning baseline».
3. **Роль кандидата описана через коммиты и «требует подтверждения»** — это противоречит новому контексту и должно быть заменено на подтверждённое владение AI/ML-направлением.
4. **Сводная таблица технологий слишком узкая для Master Portfolio**: отсутствуют целые пласты (audio/edge AI, fuzzy matching, DuckDB, планировщики, CI/CD, Nginx, AWS для AI Creative, frontend-инструменты), а несколько строк смешивают разные технологии.
5. **Границы проектов местами размыты**: DevLink / Remote Access, Factory / Encoder, RadarTerra / Zemelny, AI Creative / JobPlace. Это не ошибки фактов, но их нужно явно зафиксировать.
6. **Production и deployment нигде не смешаны намеренно, кроме AI Event Assistant**, где русский и английский блоки противоречат друг другу.
7. **Gurnalu, Future War Simulator, Food Inventory (по описанию matcher) и ErikFreight (русская часть) в основном согласованы**; точечные уточнения приведены ниже.

---

## 2. Реальные противоречия и необходимые исправления

### P0 — исправить обязательно

| # | Раздел | Проблема | Подтверждение | Что исправить |
|---|---|---|---|---|
| 1 | §1 B, F | Утверждается: «Stage 3 (tools/entity queries) по README ещё не завершён», «проверка требует развёрнутой AWS-среды». | `expoplatform/ai-event-assistant/README.md:49` действительно говорит «Not yet built… (stage 3)», но `doc/EP-42404_STATUS.md:8` фиксирует **этап 4**, сборку `274e230`, **928 тестов**, ручной тест на dev-ALB; в коде есть `orchestrator/classify.py`, `execute.py`, `filters.py`, `grounding.py`, `sql/registry.py`. | Заменить на: README устарел; Stage 3 реализован (intent classification, Query Spec, SQL/registry, grounding), Stage 4 проходил ручное тестирование; **dev-деплой подтверждён**. Отметить, что README — исторический документ. |
| 2 | §1 F vs §1 G | Русский Results: «проверка требует развёрнутой AWS-среды»; английский Resume: «Packaged and **deployed** the service on AWS ECS Fargate». | `EP-42404_STATUS.md` — dev задеплоен и вручную протестирован; `DEPLOYMENT.md` — pipeline `dev` с деплоем и smoke-test. Production-деплой не подтверждён. | Согласовать: **dev deployment подтверждён; production — нет**. В английском оставить `deployed to a dev environment`, не `production`. |
| 3 | §1 D/E/F | Указано только «39 test-файлов»; не упомянуты 928 тестов и Stage 4. | `EP-42404_STATUS.md:8` — «928 тестов». | Добавить: «39 test-файлов / 928 тестов по операционному логу»; не выдавать число файлов за число тестов. |
| 4 | §15 A–F | Factory описан как стенд «подготовки датасета, **обучения** и валидации»; E — «подготовка воспроизводимого fine-tuning baseline»; F — «обучение вынесено в optional-режим». | `radio-embedding-factory/README.md:162` — roadmap «Baseline benchmark + fine-tuning — 🔲 **Не начато**»; в `src/radio_embedding_factory/` нет модулей `train/`, `eval/`, `benchmark/`; есть `units/`, `pairs/`, `review/`, `report/`, `api/`. | Переписать: Factory **готовит датасет, пары, splits, leakage-report, review API и Gold Set**; обучение и benchmark **не реализованы** и вынесены в `profanity_fuck`/Encoder. `sentence-transformers`/`torch` в `train` extra — **заявленная, но не используемая** зависимость. |
| 5 | §15 F / §16 | Создаётся впечатление, что Factory обучает модель, а Encoder только оценивает. | Encoder (`profanity_fuck/src/radio_embedding/`) содержит `dataset/`, `train/`, `benchmark/`, `eval/`, `models/` и реальные эксперименты `baseline`, `exp_001_e1_w0`, `exp_002_e4_w0`. | Явно зафиксировать границу: **Factory = data/contract/review**; **Encoder = dataset + training + benchmark + experiments**. Метрики Spearman относятся только к Encoder. |
| 6 | §17 A/B | DevLink описан как самостоятельный шлюз/мобильное приложение. | `devlink/README.md` — «**Independent remote coding module** used by the current web tab and designed to be consumed by a future Android application»; `server/package.json` — «backend for the remote-dev module (Розробка tab + future Android client)». | Указать: DevLink — **встраиваемый модуль** удалённой разработки (server + framework-neutral TS client + React component), а не отдельный продукт; Android-клиент — **планируется**, не реализован. |
| 7 | §18 C | «Отдельно от DevLink…» звучит как установленная связь/разделение. | В `remote_access/` нет ссылок на DevLink, `8820`, `remote-dev`; в DevLink нет ссылок на `remote_access`. Даты: Remote Access — 2026-08-09…10, DevLink — 2026-10-27. | Заменить на: «Связь с DevLink по коду **не подтверждена**; проекты выглядят независимыми, но хронология допускает эволюцию. Требует уточнения». |
| 8 | §21 B vs G | Русский: Fleet — только read/acknowledge API, Fleet AI не включён. Английский Overview: «covering sales-call processing **and fleet operations**». | `ErikFreight/README.md`: «**MVP vertical slice** for the AI Sales Assistant… **Fleet AI workflow and live vendor integrations are intentionally not enabled**»; `modules/fleet/router.py` — только exceptions/load mappings, без LLM. | В английском: `sales-call processing with a read/acknowledge fleet exception API`; не создавать впечатление реализованного Fleet AI. |
| 9 | §22 F | Метрики F0.5 = 1.0 приведены без оговорки, что semantic-компонент мог быть отключён. | `configs/product_matching.yaml` — `use_semantic: true`, но `sentence-transformers` — **optional** (`pyproject.toml [semantic]`); `outputs/processing_audit.csv` **не содержит** semantic score; fallback перераспределяет вес. | Указать: метрики получены на текущем датасете; **не доказано**, что semantic-компонент был активен. Формулировать как «hybrid matcher с опциональным semantic; на данном прогоне вклад semantic не подтверждён артефактами». |
| 10 | §5 F | Домен `jobplace.com.ua` выглядит как принадлежность AI Creative к JobPlace. | `ai-creative-evaluator-main/README.md:5` — `Live: http://jobplace.com.ua`; `ADBOT_LAUNCH.md` — `http://jobplace.com.ua/static/chat.html`. Пользователь подтвердил: **общий хостинг, разные проекты**. | Добавить: «Размещён на общем хосте `jobplace.com.ua` (путь `/static/chat.html`), отдельно от JobPlace Analytic; домен не является принадлежностью продукта». |

### P1 — исправить для согласованности

| # | Раздел | Проблема | Подтверждение | Что исправить |
|---|---|---|---|---|
| 11 | §2 F | «Production-метрики/нагрузка не подтверждены» — верно, но не отмечено, что production-контур **документирован**. | `recommendation-service/docs/deployment.md:35-41` — окружения `prod-main`, `prod-hyve`, promotion dev → prod. | Добавить: «production-окружения и promotion-path описаны; фактический трафик и метрики — нет». Не утверждать, что production отсутствует. |
| 12 | §3 F | «публичный generation entrypoint» — статус публичности не подтверждён. | `API_CONTRACTS.md:7-13` подтверждает internal-only для retrieval; для generation явного «public» нет. | Заменить на «внешняя точка входа для клиентов» или «единственный сервис, доступный вызывающей стороне», без слова «публичный». |
| 13 | §19 + сводная таблица, строка 5 | RadarTerra указан в строке `React + TypeScript`. | `web/index.html`, `web/app.js`, `web/styles.css` — vanilla HTML/CSS/JS; React/TS в проекте не найдены. | Убрать RadarTerra из React-строки; указать `Vanilla JS + HTML/CSS` для Web UI. В §19 добавить это в стек. |
| 14 | Сводная таблица, строки 8–9 | Смешаны официальный OpenAI API, OpenAI-compatible gateway и локальный Ollama. | §1/§5 — официальный OpenAI; §6 — `LLM_PROVIDER=openai`, Base URL = Cloudflare AI Gateway, модели `gpt-5.6-luna` / `@cf/qwen/qwen3-30b-a3b-fp8`; §8/§10/§19 — Ollama. | Разделить на три строки: **OpenAI API (official)**, **OpenAI-compatible gateway / Cloudflare AI Gateway**, **Ollama (local)**. Для каждой — свои проекты и статус. |
| 15 | Сводная таблица, строка 24 | `WebAuthn + AES-GCM / Fernet` объединяет два разных security-стека. | Gurnalu — WebAuthn + AES-256-GCM; Workspace — Fernet для секретов. | Разделить: `WebAuthn / CBOR-COSE` (Gurnalu), `AES-256-GCM` (Gurnalu), `Fernet` (Workspace), `JWT / Google OAuth` (Workspace, JobPlace, RadarTerra). |
| 16 | §15 D | `sentence-transformers`, `torch`, `scikit-learn` показаны как optional-стек Factory. | В Factory нет кода обучения; roadmap — «не начато». | Пометить как **заявленные/не используемые** или убрать из Core; перенести в раздел «планируемое». |
| 17 | §5 C/D | Не указаны реальные infra-компоненты AI Creative. | `README.md`: Nginx production reverse proxy, GitHub Actions → AWS EC2; `infra/setup-aws.sh`: ECR/ECS/IAM; `.github/workflows/deploy.yml`: SSH deploy + healthcheck. | Добавить Nginx, GitHub Actions, AWS EC2/ECR/ECS (IaC-скрипт) в стек AI Creative с пометкой «конфигурация/деплой, фактический статус требует подтверждения». |
| 18 | §1 E, §2 E, §3 E, §6/§7 A | Роль описана через количество коммитов и «какие модули ваши». | Новый контекст: AI/ML — зона ответственности кандидата; авторство коммитов не показатель. | Удалить commit-based формулировки. Заменить на: «AI/ML-архитектура, выбор моделей/библиотек, интеграция и технический контроль — подтверждены кандидатом». Для backend/инфры — уточнять отдельно, без привязки к коммитам. |
| 19 | §11 A/C | «2 tutorial-скрипта» — верно, но `AI Navigation` указан как используемая технология. | `Assets/TutorialInfo/Scripts/Readme.cs`, `.../Editor/ReadmeEditor.cs`; `Packages/manifest.json` содержит пакеты, но NavMesh/сцена не настроены. | Пометить `AI Navigation`, `Timeline`, `Visual Scripting` как **declared in manifest**, не как использованные. Unity-среда — только каркас. |
| 20 | §20 / §19 | Возможная связь RadarTerra и Zemelny не зафиксирована. | Общая предметная область (недвижимость), но разные стеки: RadarTerra — Python/A2A/MCP + vanilla JS; Zemelny — Next.js + статические данные. Общих импортов/данных/API не найдено. | Добавить явную фразу: «Связь по коду/данным не обнаружена; общая только предметная область». |

---

## 3. Результаты точечных технических проверок

### 3.1. AI Event Assistant

- **Stage 3/4 реализованы.** `README.md` — устаревший источник (прямо говорит «Not yet built… stage 3»), но `EP-42404_STATUS.md` описывает этап 4, ручное тестирование, аудит словаря recommendation-service, 928 тестов.
- **Компоненты Stage 3 подтверждены кодом:** `orchestrator/classify.py` (intent classification), `execute.py` (tool execution, failures-as-values), `filters.py`, `grounding.py`, `intents.py`, `router.py`, `sql/registry.py` (9 сущностей, mandatory predicates).
- **Dev-деплой подтверждён:** `EP-42404_STATUS.md:8` — build `274e230`, ALB, ручной тест; `DEPLOYMENT.md` — pipeline dev → ECS → smoke test. **Production не подтверждён.**
- **Тесты:** 39 файлов, 928 тестов по логу. В отчёте лучше указывать обе цифры.
- **Секреты:** в статус-логе есть URL и токен тенанта. **Не переносить их в отчёт/CV.** В текущем отчёте их нет — сохранить это правило.

### 3.2. Recommendation Service

- **Conductor** — FastAPI (`src/conductor/conductor/api.py:11`), routing passthrough/hot/cold, canary, ECS lifecycle — подтверждено README.
- **Production-контур документирован:** `docs/deployment.md` — `prod-main`, `prod-hyve`, promotion dev → prod вручную. Это не доказательство текущего трафика, но опровергает формулировку «production не подтверждён» в мягкой форме; правильнее — «production-путь описан, метрики неизвестны».
- **OpenAI embeddings** — `app/embedders/openai_embedder.py`, модель `text-embedding-3-small`; подтверждено.
- **pgvector, RabbitMQ/pika, DuckDB, Prometheus, Streamlit diagnostics** — подтверждены зависимостями/кодом.
- **Роль:** 31 коммит — не использовать как оценку вклада. Заменить на подтверждённое владение AI/ML-частью.

### 3.3. RAG Service

- Трёхсервисная архитектура подтверждена: ingestion → Qdrant/PostgreSQL; retrieval (dense + BM25 + cross-encoder) — internal-only; generation — orchestrator с references.
- **Terraform-модули реальны:** `infra/modules/{ecs,iam,alb,route53,dynamodb,s3_bucket,...}`.
- **Модели:** Qwen3-Embedding-4B, BAAI bge-m3, fastembed — по README/конфигурации; sentence-transformers/torch — в requirements.
- **Статус:** internal retrieval + generation entrypoint; production-использование и callers не подтверждены. Формулировку «публичный generation entrypoint» смягчить.

### 3.4. AI Creative Evaluator и JobPlace

- **AI Creative** — отдельный сервис: FastAPI, OpenAI structured outputs, 9 критериев, детерминированная агрегация, Playwright + Tesseract, Telethon AdBot, PostgreSQL/Alembic, Nginx, GitHub Actions → AWS EC2. Домен `jobplace.com.ua` — общий хостинг (подтверждено пользователем), приложение живёт по `/static/chat.html`.
- **JobPlace** — Django/DRF, Qdrant + fastembed (runtime: `apps/common/qdrant_store.py`, `apps/advisor/retrieval.py`; запись — `index_qdrant`), LangGraph + Postgres/SQLite checkpoints, Cloudflare AI Gateway (`gpt-5.6-luna`, heavy `@cf/qwen/qwen3-30b-a3b-fp8`), Ollama fallback.
- **Смешения проектов нет**, но в отчёте стоит явно написать «общий хост, разные приложения» и не указывать домен как идентификатор AI Creative.

### 3.5. ErikFreight

- **AI Sales Assistant** — единственный реализованный AI-workflow: demo-call → structured extraction → validation → persist → HubSpot write preview → trace → idempotent replay.
- **Fleet** — только read/acknowledge API для `FleetException` и `FleetLoadMapping`; LLM/агента нет. `README.md` прямо: «Fleet AI workflow and live vendor integrations are intentionally not enabled».
- **Asterisk** — только план в `docs/ASTERISK_INTEGRATION_PLAN.md`, не реализован.
- **CRM/Motive** — клиенты с mock/demo-режимом; живые интеграции не включены.

### 3.6. Gurnalu

Проверка подтвердила описание; **исправлений не требуется**:

- WebAuthn реализован вручную: `cbor2`, COSE key parsing, `ALG_ES256/ES384/ES512/RS256/EdDSA`, проверка подписи, sign-count replay protection, origin check, challenge.
- AES-256-GCM: `cryptography.hazmat.primitives.ciphers.aead.AESGCM`, 32-байтный ключ, уникальный 12-байтный nonce на файл.
- CSRF/Origin, rate limiting, security headers, HttpOnly/SameSite cookies, RBAC, audit — подтверждены.
- Уточнение: при регистрации предлагаются ES256/RS256/EdDSA; ES384/ES512 поддержаны на верификации. Формулировка отчёта «ES256/ES384/ES512/RS256/EdDSA» корректна для verification, но можно указать это различие.

### 3.7. Food Inventory Matching

- Matcher: `BaseMatcher → HybridMatcher`; формула `0.55*fuzzy + 0.35*semantic + 0.10*token_coverage` + context bonus/penalty.
- `use_semantic: true` в конфиге, но `sentence-transformers` — optional; при отсутствии библиотеки/модели semantic отключается, веса перераспределяются.
- **Артефакты метрик не содержат semantic score** (`outputs/processing_audit.csv`), поэтому нельзя утверждать, что F0.5=1.0 получен с semantic. Скорее всего, решающий вклад — fuzzy + context rules; это согласуется с README («на текущем датасете этого достаточно»).
- Метрики: 39 строк, 26 accepted / 13 rejected, coverage 66.7%, false acceptance 0. Оговорка о малом датасете в отчёте уже есть.

### 3.8. DevLink и Remote Access

- **DevLink** — модуль, а не отдельный продукт: server (Express 5 + SSE, turn buffering, reconnect, approvals), framework-neutral TS client, React web component; Claude Agent SDK + Codex app-server; PIN-auth; Cloudflare Tunnel.
- **Remote Access** — самостоятельный FastAPI control center: проекты, git, файлы, агенты, approvals, события; SQLite; Cloudflare Access JWT; systemd; PWA.
- **Связи в коде нет.** Даты: Remote Access — 09–10 августа 2026; DevLink — 27 октября 2026. Хронология позволяет предположить эволюцию, но подтверждения нет. В отчёте нужно убрать утверждение «отдельно от DevLink» как факт и поставить вопрос.
- **Периоды:** у обоих проектов нет git-истории; даты файлов — не подтверждённый период работы.

### 3.9. Radio Embedding Factory и Encoder

- **Factory** (`radio-embedding-factory`): 1 коммит, 1723 строки; модули `units/`, `pairs/`, `review/`, `report/`, `input/canonical_reader.py`, `api/server.py`; FastAPI review/dataset API. **Обучения нет**, roadmap — «Baseline benchmark + fine-tuning — не начато».
- **Encoder** (`profanity_fuck`): полноценные `dataset/`, `train/`, `benchmark/`, `eval/`, `models/`, `dashboard/`; эксперименты `baseline`, `exp_001_e1_w0`, `exp_002_e4_w0`; benchmark v1 (obsolete) и v2 (не прошёл human review).
- **Результат:** Spearman 0.219 → 0.439 на **устаревшем v1** (`metrics.obsolete.json`); benchmark v2 — `reviewed: false`, `n_pos = 0` для semantic similarity, использовать с оговоркой.
- **Граница:** Factory — data contract + dataset + review; Encoder — dataset + training + evaluation + metrics. Не смешивать.

### 3.10. RadarTerra, Zemelny, Future War Simulator

- **RadarTerra** — A2A-цепочка (Query → Parser → Analyzer → Reporter), MCP-серверы, FastAPI backend, **vanilla HTML/CSS/JS Web UI** (не React), SQLite, Ollama Qwen3, OpenTelemetry, 82 test-файла. Учебный стенд по README.
- **Zemelny** — Next.js 14 + React 18 + TypeScript + Tailwind + shadcn/ui, статические данные, без backend/БД/API. Связи с RadarTerra по коду/данным нет; общая только предметная область.
- **Future War Simulator** — Unity 6000.5.3f1, URP, SampleScene, 2 tutorial-скрипта (`Readme.cs`, `ReadmeEditor.cs`), спецификации. Симуляции, геймплея, AI, боевых механик нет. `AI Navigation`/`Timeline`/`Visual Scripting` — только пакеты в manifest. Описание в отчёте корректно; усилить пометку «declared, not used».

---

## 4. Полнота технологического профиля

### 4.1. Чего не хватает в top-30

Ниже — подтверждённые технологии, которые отсутствуют в сводной таблице или спрятаны в одну строку. Их нужно добавить, **не сокращая** AI/ML-часть.

| Направление | Технологии / инструменты | Проекты | Уровень |
|---|---|---|---|
| Audio / edge AI | PySide6/Qt, sounddevice/PortAudio, WebRTC VAD (`webrtcvad-wheels`), openWakeWord, ONNX Runtime, NumPy/SciPy DSP | MYKOLA AI | runtime |
| Fuzzy / matching | RapidFuzz, token coverage, context rules, `intfloat/multilingual-e5-small` | Food Inventory | runtime / optional |
| Data / analytics | DuckDB, PyArrow, Jupyter, pandas, NumPy, SciPy | Recommendation, EDA, Encoder, JobPlace | runtime |
| Scheduling / jobs | APScheduler, cron/systemd timers | SPEKTR, Remote Access, JobPlace | runtime |
| Desktop / UI | Qt widgets, PySide6 | MYKOLA AI | runtime |
| Frontend | Vite, Tailwind CSS, shadcn/ui, Radix, Ant Design, MapLibre GL, Chart.js, Leaflet, Lucide | Pugach, static-moov, Gurnalu, Workspace, Zemelny, JobPlace | runtime |
| Integration | Telegram Bot API (через Telethon), HubSpot API, Motive API, OLX scraping, GDELT, MediaCloud | ErikFreight, JobPlace, RadarTerra, SPEKTR | runtime / mock |
| Security | JWT, Google OAuth, PyJWT, bcrypt, cbor2, cryptography, Fernet, CSRF, rate limiting | Gurnalu, Workspace, RadarTerra | runtime |
| Infra / CI | Nginx, GitHub Actions, AWS EC2, AWS ECR/ECS (AI Creative), Cloudflare Access, Cloudflare Tunnel, tmux/pty, systemd | AI Creative, DevLink, Remote Access, Pugach, Workspace | infra |
| Observability | OpenTelemetry, Jaeger/OTLP, Prometheus client, structlog | RadarTerra, Recommendation | runtime |
| CV / OCR | Playwright, Tesseract (`pytesseract`), Pillow, OpenAI vision | AI Creative | runtime |
| GIS | GDAL/PROJ, rasterio, rioxarray, xarray, geopandas, shapely, pyproj, H3, OSMnx/pyrosm (optional), pystac-client | Pugach / MapForge | runtime / optional |
| Document processing | trafilatura, pypdf, python-docx, openpyxl, BeautifulSoup/lxml | Workspace, JobPlace, RAG, static-moov | runtime |
| Agent infra | Claude Agent SDK, Codex app-server, A2A SDK, MCP SDK, JSON-RPC, SSE, approval flows | DevLink, Remote Access, RadarTerra | runtime |
| ML methods | hard-negative mining, contrastive fine-tuning, leakage audit, group-aware splits, Bayesian Beta-prior, Leiden community detection | Encoder, Factory, SPEKTR, static-moov | runtime |

### 4.2. Строки, которые нужно разделить

1. **Строка 8 `OpenAI API`** → `OpenAI API (official)` + `OpenAI-compatible gateway / Cloudflare AI Gateway`. JobPlace использует gateway, а не официальный API напрямую; AEA/AI Creative/RAG/News Analyzer/Recommendation — официальный OpenAI SDK (с оговоркой по конкретному endpoint).
2. **Строка 9 `Ollama / OpenAI-compatible LLM`** → `Ollama (local)` + `OpenAI-compatible API` отдельно. Workspace может использовать внешний API, Pugach/RadarTerra/SPEKTR/static-moov — Ollama.
3. **Строка 10 `Embeddings (OpenAI / sentence-transformers / fastembed)`** → три строки с разными статусами: OpenAI embeddings (Recommendation), fastembed (JobPlace), sentence-transformers (RAG/SPEKTR/Encoder), semantic matcher (Food Inventory — optional/unconfirmed).
4. **Строка 24 `WebAuthn + AES-GCM / Fernet`** → `WebAuthn/CBOR-COSE` (Gurnalu), `AES-256-GCM` (Gurnalu), `Fernet` (Workspace).
5. **Строка 18 `AWS ...`** → добавить AI Creative (EC2/ECR/ECS setup), Recommendation (prod-main/prod-hyve), RAG (VPC/Secrets Manager), AEA (ECS/CloudWatch).
6. **Строка 20 `Docker / Docker Compose — почти все`** → перечислить явно; у Zemelny, News Analyzer, EDA, MYKOLA Docker нет.
7. **Строка 21 `GitLab CI / Bitbucket Pipelines`** → добавить GitHub Actions (AI Creative), указать, что Workspace имеет `.gitlab-ci.yml`.

### 4.3. Статусы, которые нужно уточнить

- **Factory:** `sentence-transformers`, `torch`, `scikit-learn` — **заявленные, не используемые** (обучение не начато).
- **Food Inventory:** `sentence-transformers` — **optional**, вклад в метрики не подтверждён.
- **static-moov:** `local-ml` extra (torch/transformers/sentence-transformers) — **optional**, Milestone 2+; не считать частью runtime.
- **env_war:** `AI Navigation`, `Timeline`, `Visual Scripting` — **declared in manifest**, не использованы.
- **MYKOLA:** STT/TTS/локальная LLM — **planned**, не реализованы; Ollama — целевой runtime, не подтверждён в коде.
- **RadarTerra:** PostgreSQL/Qdrant/Cloudflare Tunnel — **planned по README**, текущее хранилище — SQLite.
- **ErikFreight:** Asterisk, live CRM/Motive — **planned/mock**, не включены.
- **Workspace:** Ollama — один из режимов, не единственный; внешние API — через конфигурацию.

### 4.4. Рекомендуемая структура таблицы

Добавить колонки:

- **Evidence level:** `runtime` / `infra` / `dependency` / `docs` / `planned`.
- **Optional?** да/нет.
- **Ownership:** AI/ML, backend, infra, frontend — чтобы при сборке специализированных CV можно было фильтровать.

Это позволит сохранить широту, не выдавая planned/optional за production.

---

## 5. Вопросы кандидату (12)

Сгруппированы; вопросы об авторстве AI/ML-части и количестве кода удалены.

### Периоды и эволюция

1. **Проекты без git.** Подтвердите реальные периоды работы для: AI Creative Evaluator, Radio Embedding Encoder (`profanity_fuck`), Delivery EDA, Gurnalu, News Analyzer, DevLink, Remote Access, ErikFreight, Zemelny. Даты файлов — не доказательство.
2. **DevLink и Remote Access.** Что появилось раньше? Является ли DevLink развитием/модулем Remote Access, или это независимые проекты? Почему даты файлов расходятся (август vs октябрь)?
3. **RadarTerra и Zemelny.** Это связанные проекты (общая кодовая база, данные, продукт) или независимые real-estate-демо? Если связаны — как?

### Статус и использование

4. **Статус проектов.** Подтвердите по группам: ExpoPlatform (AEA, Recommendation, RAG) — коммерческие/контрактные? JobPlace/Workspace — собственный продукт? RadarTerra — учебный/рабочий? ErikFreight/Food Inventory — контракт/тестовое/личное? Military-кластер — личное/research/заказ?
5. **Production/pilot.** Какие системы реально работали в production или пилоте и для кого: AEA (dev/prod?), Recommendation (`prod-main`/`prod-hyve`), RAG (internal callers), JobPlace, Workspace, Gurnalu, DevLink/Remote Access?
6. **AI Event Assistant.** Подтвердите, что Stage 3/4 (tools/entity queries, grounding, SQL registry) реализованы и проверены на dev; был ли production-деплой или только dev-ALB? README проекта устарел — можно ли его игнорировать как источник статуса?
7. **ErikFreight.** AI Sales и Fleet когда-либо запускались с реальными CRM/Motive/Asterisk, или только demo/dry-run? Планируется ли Fleet AI как отдельный этап?

### Результаты и публикация

8. **Метрики и масштаб.** Есть ли подтверждённые цифры: JobPlace (вакансии/резюме/пользователи/регионы), Recommendation/RAG (трафик, размер корпуса, latency), SPEKTR (объём/качество прогнозов), Encoder (можно ли публиковать 0.219→0.439 с оговоркой obsolete), Food Inventory (39 строк — реальные данные?).
9. **NDA и публичность.** Какие бренды/домены/отрасли можно раскрывать; какие проекты только в NDA-safe формулировках; какие исключить из публичного CV (military, OSINT, Telegram-инструменты, персональные данные)?
10. **AI Creative и домен.** Подтвердите: `jobplace.com.ua` — общий хостинг, AI Creative доступен по `/static/chat.html`, это отдельное приложение; можно ли указывать этот URL в резюме или лучше NDA-safe описание?

### Технические уточнения

11. **Food Inventory semantic.** Использовался ли `sentence-transformers` в прогоне, который дал F0.5=1.0, или метрики получены на fuzzy + context rules? Нужно ли указывать semantic как реально применённый компонент?
12. **Optional/planned.** Какие опциональные/запланированные компоненты реально запускались: semantic matcher (Food Inventory), `local-ml` extra (static-moov), Ollama-модели в Pugach/RadarTerra/SPEKTR, Android-клиент DevLink, STT/TTS в MYKOLA?

---

## 6. Предварительная классификация 22 проектов

Категории: **A** — Core AI/ML; **B** — AI Platform & Engineering; **C** — Adjacent/Supporting; **D** — Restricted/Publication Review.

Классификация не исключает проект из портфолио; она показывает основной профиль и вторичные компетенции.

| # | Проект | Основная | Вторичные | D | Обоснование |
|---|---|---|---|---|---|
| 1 | AI Event Assistant | A | B | — | LLM-ассистент + multi-tenant backend, AWS |
| 2 | Recommendation Service | A | B | — | recommender, embeddings, scoring + ECS/Terraform |
| 3 | RAG Service | A | B | — | hybrid RAG, reranking + сервисная архитектура |
| 4 | MYKOLA AI | A | C | — | audio/edge AI: VAD, wake word, калибровка; LLM — planned |
| 5 | AI Creative Evaluator | A | B | — | LLM-as-a-Judge, OCR, vision + backend |
| 6 | JobPlace Analytic | A | B | — | LLM/RAG/forecasting + Django/данные |
| 7 | JobPlace Workspace Platform | B | A | — | multi-tenant AI platform, agents, security |
| 8 | SPEKTR News Forecasting | A | B | — | NLP, clustering, forecasting, LLM |
| 9 | News Analyzer (OSINT) | A | C | **D** | LLM-анализ новостей; OSINT/геополитика |
| 10 | Mooving Pugach | A | B | **D** | retrieval + geospatial forecasting; military |
| 11 | Future War Simulator | C | — | **D** | Unity-каркас, спецификации; military |
| 12 | Delivery EDA / Forecast | A | C | **D** | ML-прогноз, EDA; военные журналы |
| 13 | Gurnalu Secure Storage | B | — | **D** | security/backend; служебные документы |
| 14 | static-moov | A | B | **D** | NLP/graph analytics, local LLM; радио перехваты |
| 15 | Radio Embedding Factory | A | B | **D** | dataset/contract/review для embedding-модели |
| 16 | Radio Embedding Encoder | A | — | **D** | fine-tuning, benchmark, retrieval-метрики |
| 17 | DevLink | B | A | — | agent infrastructure, SSE, Claude/Codex |
| 18 | Remote Access Control Center | B | A | — | control plane, JWT, PWA, systemd |
| 19 | RadarTerra | A | B | — | A2A/MCP agents, backend, observability |
| 20 | Zemelny | C | — | — | Next.js frontend-демо без backend |
| 21 | ErikFreight | A | B | — | AI Sales Assistant POC + FastAPI/Postgres |
| 22 | Food Inventory Matching | A | B | **D** | fuzzy/semantic matching; военные запасы |

**Комментарии:**

- **D** — это флаг «нужна проверка NDA/публичных ограничений», а не исключение. Для D-проектов в CV использовать NDA-safe названия и не раскрывать заказчика, дислокацию, источники данных.
- **A + B** у многих проектов означает, что в CV можно показывать и AI/ML, и платформенную часть — в зависимости от вакансии.
- **C** у MYKOLA — из-за ранней стадии (Phase 0/1) и отсутствия LLM/STT/TTS; при этом audio ML — реальная компетенция.
- **C** у env_war — только каркас; не позиционировать как симулятор.
- **B** у Workspace — платформенная часть сильнее, чем отдельная ML-модель.

---

## 7. Рекомендации по улучшению Master Portfolio

### P0 — сделать до сборки CV

1. **Исправить §1 (AEA):** Stage 3/4, dev-деплой, 928 тестов, устаревший README. Убрать противоречие между русским и английским блоками.
2. **Исправить §15/§16:** Factory не обучает; обучение и метрики — в Encoder. Убрать «fine-tuning baseline» из Factory.
3. **Убрать все commit-based оговорки** («31 коммит», «34 коммита», «88 коммитов», «какие модули ваши»). Заменить единым блоком: «AI/ML-архитектура, выбор моделей/библиотек, интеграция и технический контроль подтверждены кандидатом». Для backend/инфры — отдельная формулировка, без коммитов.
4. **Исправить §21:** Fleet — read/acknowledge API, не AI-workflow; английский Overview привести в соответствие.
5. **Исправить сводную таблицу:** RadarTerra — vanilla JS; разделить OpenAI/gateway/Ollama; разделить WebAuthn/AES-GCM/Fernet.
6. **§22:** оговорить, что semantic-компонент не подтверждён в прогоне метрик.

### P1 — для полноты Master Portfolio

7. **Добавить project matrix** (проект, тип, период, статус, категория, AI/ML-компоненты) в начало отчёта — это ускорит сборку 5–10 CV.
8. **Расширить tech table** до 45–60 строк с колонками `Evidence level`, `Optional`, `Ownership`; добавить audio, fuzzy, DuckDB, APScheduler, Nginx, GitHub Actions, EC2, Vite/Tailwind, Ant Design, Chart.js, Leaflet, tmux/pty, systemd, cbor2, cryptography, RapidFuzz, PySide6, sounddevice, WebRTC VAD, openWakeWord, ONNX.
9. **Добавить раздел «Planned / optional / not implemented»** — единый список, чтобы planned не попадало в CV как опыт.
10. **Добавить раздел «Project boundaries»**: Factory↔Encoder, DevLink↔Remote Access, RadarTerra↔Zemelny, AI Creative↔JobPlace (общий хостинг).
11. **Добавить в каждый проект поле «AI/ML ownership»** — что именно кандидат выбирал/контролировал (модель, библиотека, алгоритм, workflow, интеграция).
12. **Уточнить AI Creative infra** (Nginx, GitHub Actions, AWS EC2/ECR/ECS) и явно отделить конфигурацию от подтверждённого деплоя.

### P2 — качество и доказательность

13. **Ввести поле «Deployment status»** для каждого проекта: `dev`, `prod`, `pilot`, `local only`, `config only`, `unknown`. Не смешивать конфигурацию с работой.
14. **Ввести поле «Evidence»** со ссылкой на файл/раздел — особенно для метрик и production-утверждений.
15. **Сохранить и усилить оговорки по метрикам:** 39 строк Food Inventory; obsolete v1 Encoder; 82 test-файла RadarTerra (не «82 успешных теста»); 610/433 теста Pugach — по README, не прогонялись.
16. **Не добавлять Kubernetes, Terraform-экспертизу, CV-экспертизу и т.п. без подтверждения.** В отчёте уже есть осторожные формулировки — сохранить их.
17. **Проверить, что в отчёт не попали секреты** из `EP-42404_STATUS.md` (URL ALB, tenant token). Сейчас их нет; при будущих правках не копировать.

---

## 8. Ограничения аудита

- Проверка точечная: открывались только файлы, указанные в разделе 2–3; полный повторный анализ 22 репозиториев не выполнялся.
- Тесты не запускались; числа тестов взяты из README/статус-логов/структуры.
- Production-статус нигде не подтверждён запуском или внешним мониторингом; выводы основаны на документации и конфигурации.
- Даты без git — даты файлов, а не подтверждённые периоды.
- Роль и ownership AI/ML приняты по подтверждению кандидата; вклад в backend/инфраструктуру по-прежнему требует отдельного уточнения.
- NDA-статус проектов не проверялся юридически; флаг **D** — это приглашение к проверке, а не юридическое заключение.

<!-- END OF BRIEF -->
