# Portfolio Final Check

Точечная финальная проверка перед консолидацией. Дата: 2026-11-24.
База: `PROJECT_PORTFOLIO_REPORT_HP.md`. Основной отчёт не изменялся, проекты не изменялись.
Проверялись только README, структура каталогов и метаданные. Приложения, тесты, benchmarks и git-история не запускались и не анализировались. Реальные корпуса, транскрипты, документы, логи и медиа не открывались.

**Ограничение по «второму ноутбуку».** Второй ноутбук к этой машине не подключён: `/media/nik` пуст. Сверка выполнена по рабочему каталогу `/home/nik/work` на текущей машине. Утверждать, что каталоги второго ноутбука проверены, нельзя — это отдельная, невыполненная проверка.

---

## 1. DevLink и Remote Access Control Center

**Вывод: два самостоятельных проекта с частично пересекающейся функциональностью.**

- **DevLink** — `/home/nik/work/my/devlink`. По README это «independent remote coding module», встраиваемый модуль: `server/` (Express, SSE, буферизация хода, reconnect, approvals), framework-neutral TypeScript client, React-компонент для вкладки «Розробка». Провайдеры — Claude Agent SDK и Codex app-server. Вход по PIN, Cloudflare Tunnel. Android-клиент заявлен как будущий, не реализован.
- **Remote Access Control Center** — `/home/nik/work/my/remote_access`. Самостоятельный FastAPI control center (порт 8080): реестр проектов, git-состояние, файлы, агенты, approvals, события; SQLite, JWT/Cloudflare Access, systemd, PWA.

Перекрёстных ссылок нет: в `remote_access/` нет упоминаний DevLink, `8820`, `remote-dev`; в DevLink нет ссылок на `remote_access`. Разные стеки (Node/Express против Python/FastAPI), разные точки входа, разные модели аутентификации.

**Не объединять.** Сходство функций (удалённая работа с агентом) не является доказательством одной системы. Хронология (Remote Access — август 2026, DevLink — октябрь 2026) допускает эволюцию, но подтверждения в коде нет. Формулировка отчёта «отдельно от DevLink» должна быть мягче: связь по коду не подтверждена, проекты независимы.

---

## 2. static-moov / Radio Embedding Factory / profanity_fuck

Три разных проекта. Не объединять; связь — только поток данных, и только в одну сторону.

```
static-moov  (/home/nik/work/my/militar/static-moov)
  └─ output_v2/  — канонический контракт данных (manifest.json + artifacts:
     records, episodes, turns, scenes, entities, groups, ...)
        │  read-only
        ▼
radio-embedding-factory  (/home/nik/work/my/militar/radio-embedding-factory)
  └─ canonical_reader.py → units → pairs → splits + leakage report
     → review queue / Gold Set → dataset report + review API (8901)
     └─ обучение и benchmark НЕ реализованы (roadmap: «не начато»)

profanity_fuck  (/home/nik/work/my/militar/profanity_fuck)
  └─ собственный путь: raw Excel → corpus/contextual units → pairs
     → splits → train → benchmark → eval → experiments
     (baseline, exp_001_e1_w0, exp_002_e4_w0)
     └─ импортов/путей к Factory или static-moov не найдено
```

- **static-moov** — самостоятельный аналитический проект (эпизоды, атрибуция, группы, карта, API, frontend) и владелец `output_v2/`. Не «источник данных» для двух других в смысле принадлежности.
- **Factory** — потребляет контракт `output_v2/` только на чтение; готовит датасет, пары, splits, leakage-audit, review API и Gold Set. Обучения и benchmark в нём нет.
- **profanity_fuck (Encoder)** — независимый экспериментальный encoder со своим корпусом, обучением, benchmark и метриками. Строит датасет из собственного входа (`--data`, по умолчанию `DATA_DIR`), а не из `output_v2/`. Метрики (Spearman и т.п.) относятся только к нему.

`static-moov` не является компонентом Factory или Encoder.

---

## 3. Сверка девяти проектов Militar

Все девять существуют. Оригинальные пути:

| # | Проект | Путь | Статус |
|---|---|---|---|
| 1 | SPEKTR News Forecasting | `/home/nik/work/my/jobplace/news_forecast/docker_volumes/news_forecasting` | есть |
| 2 | Radio Embedding Factory | `/home/nik/work/my/militar/radio-embedding-factory` | есть |
| 3 | Delivery EDA / Forecast | `/home/nik/work/my/militar/EDA` | есть |
| 4 | static-moov | `/home/nik/work/my/militar/static-moov` | есть |
| 5 | News Analyzer | `/home/nik/work/news_analizer` | есть |
| 6 | Gurnalu | `/home/nik/work/my/militar/gurnalu` | есть |
| 7 | Mooving Pugach | `/home/nik/work/my/militar/mooving_pugach` | есть |
| 8 | Radio Embedding Encoder | `/home/nik/work/my/militar/profanity_fuck` | есть |
| 9 | Future War Simulator | `/home/nik/work/my/militar/env_war/UnityProject` | есть |

Только семь из девяти лежат внутри `my/militar`: SPEKTR и News Analyzer — вне его. Это не пропуск, а фактическое расположение.

**Дополнительные каталоги в `my/militar` — не новые проекты:**

- `_archive/чат` — v1-предшественник static-moov (radio-intercepts v1); `_archive/moving_static_trafaret` — промежуточный scaffold. Оба архивированы, актуальный код перенесён в static-moov.
- `миллитар/static-moov/` — частичный дубликат (только `frontend/`); канонический static-moov на уровень выше.
- `дельта/webapp` — `tactical-map-poc`, companion PoC к Future War Simulator (карта + NATO-символика), не самостоятельный проект.
- `бэтстре/` — один концепт-документ.
- `презентации`, `док, литература` и подобные папки — материалы, не проекты.
- `/home/nik/work/my/open_promin/mooving_pugach` — копия спецификации (1 коммит); канонический Pugach — в `my/militar/mooving_pugach`.

Пропусков в списке из девяти нет. Новых самостоятельных проектов в группе не обнаружено.

---

## 4. NDA-safety: категории риска и безопасные формулировки

Только категории. Чувствительные значения не открывались и не переносятся.

| Категория риска | Не переносить | Безопасная формулировка (уровень задачи) |
|---|---|---|
| Содержимое перехватов | тексты, фрагменты, цитаты | «обработка исторических транскрибированных записей» |
| Идентификаторы связи | позывные, частоты, каналы | «атрибуция говорящих и группировка по каналам связи» |
| Геоданные | координаты, маршруты, привязки к местности | «пространственный анализ и визуализация перемещений» |
| Организационная структура | подразделения, части, должности | «иерархическая модель сущностей» |
| Время и операции | реальные интервалы, оперативные детали | «временные ряды и событийная аналитика» |
| Служебные процессы | регламенты, процедуры, источники | «внутренние процессы и доменные правила» |
| Персональные данные | имена, аккаунты, идентификаторы | «ролевой доступ и разграничение прав» |
| Документы и медиа | сканы, PDF, фото, аудио | не упоминать как артефакты |

Правило: в портфолио и CV описывается **инженерная задача** (архитектура, алгоритм, ML/NLP-подход, стек, результат), а не предметная область данных. NDA-safe формулировка — описание технической задачи, а не вымышленное название продукта.

---

## 5. Необходимые корректировки Master Portfolio

Только фактические расхождения. Стилистика и широта не затрагиваются.

1. **§1 AI Event Assistant** — README устарел: Stage 3 реализован, Stage 4 проходил ручное тестирование, dev-деплой подтверждён (сборка `274e230`), по операционному логу 928 тестов. Убрать «Stage 3 не завершён» и «требует развёрнутой AWS-среды»; согласовать русский и английский блоки: dev — да, production — нет.
2. **§15/§16 Factory vs Encoder** — Factory готовит датасет/контракт/review; обучение и benchmark не реализованы (roadmap «не начато»). Убрать «fine-tuning baseline» и «обучение в optional-режиме»; `sentence-transformers`/`torch` — заявленные, не используемые. Метрики — только Encoder.
3. **§17/§18 DevLink / Remote Access** — DevLink — встраиваемый модуль, Android только планируется; связь с Remote Access по коду не подтверждена (см. §1 выше).
4. **§21 ErikFreight** — Fleet — только read/acknowledge API без LLM; в английском Overview убрать «fleet operations», оставить «sales-call processing with a read/acknowledge fleet exception API».
5. **§19 + сводная таблица** — RadarTerra Web UI на vanilla HTML/CSS/JS, не React/TypeScript; убрать его из строки React.
6. **Сводная таблица** — разделить `OpenAI API (official)`, `OpenAI-compatible gateway / Cloudflare AI Gateway`, `Ollama (local)`; разделить `WebAuthn/CBOR-COSE`, `AES-256-GCM`, `Fernet`.
7. **§22 Food Inventory** — `use_semantic: true`, но semantic опционален, а артефакты метрик не содержат semantic score. F0.5=1.0 нельзя приписывать embeddings: указать, что вклад semantic не подтверждён, решающий вклад — fuzzy + context rules.
8. **Commit-based формулировки** — убрать «31 коммит», «34 коммита» и подобные как оценку роли; заменить подтверждённым владением AI/ML-направлением (архитектура, выбор моделей/библиотек, интеграция, технический контроль).

<!-- END OF FINAL CHECK -->
