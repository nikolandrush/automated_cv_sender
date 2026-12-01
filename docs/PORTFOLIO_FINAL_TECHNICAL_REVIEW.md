# Final Technical Review: Embedding Projects и AI Event Assistant

**Дата:** 2026-11-24  
**База:** `PROJECT_PORTFOLIO_REPORT_HP.md`, `PORTFOLIO_FINAL_CHECK.md`, код и документация проектов.  
**Режим:** только чтение. Исходный код, конфигурации, данные и существующие отчёты не изменялись. Git использовался как хронология, не как оценка личного вклада.  
**Ограничение:** второй ноутбук не подключён (`/media/nik` пуст), проверка выполнена только по `/home/nik/work`.

---

## Executive Summary

1. **Embedding-направление — это два независимых репозитория, а не одна система.** Общая инженерная задача (русскоязычные conversational embeddings для шумной разговорной речи с ненормативной лексикой) у них есть, но общего pipeline, общих артефактов, общего benchmark и общего кода нет. Корректная формулировка: **два самостоятельных проекта одного ML-направления**.
2. **`radio-embedding-factory` — это подготовка данных и review, а не обучение.** Реализован Milestone 1: canonical-контракт → contextual units → candidate pairs → leakage-safe splits → отчёт → локальный review API. Обучения, benchmark, Gold Set и model bundle фактически нет; roadmap Milestone 2–6 — «не начато».
3. **`profanity_fuck` (Radio Embedding Encoder) — самостоятельный полный экспериментальный контур.** Свой парсинг 5 таблиц, свои 19 072 unit, 25 898 пар, splits, fine-tuning `DeepPavlov/distilrubert-base-cased-conversational`, benchmark v2 и сохранённые эксперименты. К Factory и `static-moov` кодом не подключён.
4. **`static-moov` — владелец canonical-контракта `output_v2/`.** Factory читает его read-only; Encoder его не читает. Дизайн-партнёр Factory — именно `static-moov` (через model bundle), а не Encoder.
5. **Главный честный вывод по метрикам Encoder:** цифра «Spearman 0.219 → 0.439» относится к устаревшему benchmark v1 (`metrics.obsolete.json`). В benchmark v2 `reviewed=false`, а semantic positives равны нулю (`n_pos=0`), поэтому прирост semantic-качества **не доказан**. Fine-tuning улучшил не semantic separation, а близость внутри same-episode/hard-negative пар.
6. **AI Event Assistant — не прототип и не «только Stage 1».** README устарел. В коде реализованы Stage 1–4: multi-tenant auth и пулы, LangGraph с checkpointing, SSE, SQL-модуль, intent classification, детерминированный routing, grounding, AMQP-интеграция с recommender, turn log, ECS/CI-CD.
7. **Ключевая архитектурная идея AEA:** LLM извлекает оси запроса, а маршрутизацию, SQL и рендеринг значений выполняет детерминированный код. ID никогда не попадают в промпт; SQL parameterized и scoped по `event_id` + `allowed_ids`; grounding — проверка вхождения отрендеренных значений.
8. **Deployment:** dev-деплой подтверждён операционным логом (сборка `274e230`, ручная проверка на dev ALB). Production-деплой подтверждается пользователем и косвенными техническими свидетельствами: `ENVIRONMENT=production` в task definition и коммит `5f4c8cb` (2026-08-26) о подключении к prod-брокеру. При этом production-топология в репозитории не зафиксирована, а checkpointer sidecar не имеет volume.
9. **«928 тестов» — это число собранных тестовых случаев из операционного лога, а не число тестовых функций.** В текущем checkout: 39 test-файлов, 704 функции, 53 parametrize-декоратора; collection в этом проходе не пересчитывался.
10. **Terraform в AEA нет.** Инфраструктура — ECS task definition, скрипты, ручные шаги и Bitbucket Pipelines. Terraform относится к другим сервисам ExpoPlatform, но не к этому репозиторию.

---

# Часть 1. Embedding Projects

## 1.1 Общая задача и проверка исходной гипотезы

Гипотеза: оба репозитория создавались в рамках одного направления — подготовка корпуса, fine-tuning русскоязычной conversational embedding-модели с поддержкой ненормативной лексики и оценка на размеченном корпусе.

**Проверка:** гипотеза подтверждается только на уровне **направления**, не на уровне **системы**.

| Критерий | Факт |
|---|---|
| Общий код | Нет. Factory не импортирует Encoder и наоборот; boundary-тест Factory запрещает импорт кода Project 2. |
| Общий вход | Нет. Factory читает canonical contract `static-moov/output_v2`; Encoder сам парсит 5 исходных таблиц. |
| Обмен артефактами | Нет. Ни один артефакт Factory не читается Encoder, и наоборот. |
| Общий benchmark | Нет. У Encoder свой benchmark v2; у Factory benchmark не реализован. |
| Общие правила нормализации | Нет. Factory нормализует агрессивнее (включая `ё → е`, тире, кавычки); Encoder — только lower/collapse whitespace с сохранением `нрзб`. |
| Общая история | Нет. Factory — один коммит 2026-09-07; Encoder вообще без git. |
| Общая формулировка задачи | Да: доменный русскоязычный embedding для шумной разговорной речи, сленга и мата. |

**Вывод:** это **два самостоятельных проекта, являющихся частями одного общего ML-направления** (вариант 3), а не «два репозитория одной системы» (вариант 2). Искусственно объединять их в один продукт нельзя; связывать в портфолио — можно и полезно, но как «два проекта одного направления».

Дополнительно: **Factory задуман как Project 1 по отношению к `static-moov` (Project 2)**, а не к Encoder. Это видно из `config.py` (вход — только canonical contract Project 2), README (диаграмма границы) и тестов границы. Encoder в этой связке не участвует.

---

## 1.2 Данные: два разных корпуса, а не один

Оба проекта работают с корпусом исторических транскрибированных радиоперехватов, но **это разные версии/представления**, а не один и тот же набор файлов.

### Factory: вход через canonical contract

| Параметр | Значение |
|---|---|
| Контракт | `contract_version 1.0` |
| Dataset version | `ds_2587390b422c6eb9` |
| Producer | `project2/radio_analytics` |
| Источников в canonical | 7 |
| Records / episodes | 15 281 |
| Scenes (в dataset report) | 5 590 (из 5 739 в canonical) |
| Turns в canonical | 57 350 |
| Contextual units | 57 793 (57 350 turn + 443 `no_turns_detected`) |
| Speaker confidence | 1 059 explicit, 56 734 unresolved |
| Raw text exact rate | 1.0 |

Factory не переразбирает Excel. `canonical_reader.py` читает `manifest.json` и артефакты (`turns`, `scenes`, `episodes`, `entities`), проверяет major-версию контракта. Boundary-тест отдельно запрещает собственный XLSX-адаптер корпуса: `openpyxl` разрешён только для собственного доменного словаря.

### Encoder: собственный парсинг

| Параметр | Значение |
|---|---|
| Источников | 5 таблиц |
| Raw rows | 4 604 |
| Episodes | 4 590 |
| Episodes with turns | 4 435 |
| `no_turns_detected` | 155 |
| Units | 19 072 |
| Units с матом (detected) | 1 144 |
| «Важных» units | 91 |

Encoder воспроизводит семантику существующего preprocessing: stage1 — чтение листа, дедупликация строк по кортежу полей, объединение постов; stage2 — консервативное расслоение текста на технический заголовок, turns и operator note. Если штатный паттерн реплик не сработал, текст **не режется принудительно**: эпизод помечается `no_turns_detected`, весь текст сохраняется для ручного разбора. Внешний LLM не используется.

### Что это значит

- Пересечение по «сырому семейству» данных есть: оба корпуса — исторические расшифровки одного типа.
- Но **это не один и тот же датасет**: 5 источников против canonical из 7, разные дедупликация/нормализация/разбиение, разные unit counts и разные splits.
- Поэтому нельзя утверждать, что Encoder обучался на данных Factory, или что Factory подготовил данные для Encoder.

### Безопасный уровень описания

В отчёте и портфолио допустимы: количество источников, эпизодов, реплик, пар, splits, распределение типов пар, доля неразмеченных/неразрешённых атрибуций, факт наличия мата как доменного шума. Недопустимы: тексты, позывные, частоты, координаты, маршруты, названия файлов, реальные идентификаторы.

---

## 1.3 Radio Embedding Factory

Путь: `/home/nik/work/my/militar/radio-embedding-factory`

### 1.3.1 Назначение и границы

Заявленная задача: локальный стенд подготовки датасета, обучения и валидации русскоязычной conversational embedding-модели. Фактическая задача в текущем состоянии: **подготовка воспроизводимого датасета и очереди human review** для последующего обучения.

Границы жёстко зафиксированы:

- вход — только versioned canonical artifact contract Project 2 (`static-moov/output_v2`), read-only;
- свой XLSX-адаптер корпуса запрещён;
- выход наружу по замыслу — immutable model artifact bundle для Project 2;
- всё локально, без внешних API;
- чувствительный текст отдаётся только на loopback.

### 1.3.2 Pipeline

```
static-moov/output_v2 (manifest + turns/scenes/episodes/entities)
        │ read-only
        ▼
canonical_reader.py
        ▼
units/build.py  ──►  contextual_units.jsonl
        │             (raw / clean / normalized; no_turns сохраняются)
        ▼
pairs/mine.py   ──►  candidate_pairs.jsonl
        │             positives + hard negatives + easy negatives
        ▼
pairs/split.py  ──►  splits/{train,val,test,temporal}.jsonl
        │             + leakage_report.json
        ▼
report/         ──►  dataset_report.{json,md}, samples.json
        ▼
review/store.py ──►  review_log.jsonl → gold_set.jsonl
        ▼
FastAPI 127.0.0.1:8901 (report / samples / pairs / review / gold)
```

**Ключевые алгоритмы:**

- **Единица — turn**, три представления: raw, clean, normalized. Эпизоды без реплик не выбрасываются: 443 unit сохранены как `no_turns_detected`.
- **Детерминированная нормализация**: невидимые/специальные пробелы, тире, типографские кавычки, многоточие, повторная пунктуация, растянутые буквы, `ё → е`, NFC, схлопывание пробелов. LLM не участвует.
- **Mining пар без LLM.** Целевые категории: SAME_EPISODE 350, SAME_CONTEXT 300, SAME_EVENT_CONTEXT 300, SAME_MEANING 200; hard negatives — 6 подклассов; easy negative — UNRELATED 450.
- **Лексические признаки**: мат, сленг, отрицания, ASR-искажения, доменные термины, длина, Jaccard-порог.
- **Splits**: temporal cutoff `2026-06-01`; пары, пересекающие границу периода, отбрасываются (320 mixed pairs); «новые» пары уходят в temporal holdout; «старые» делятся group-aware 80/10/10 по компонентам связности эпизодов (union-find: одна сцена, связь парой, общий distinctive fingerprint).
- **Leakage report**: 5 проверок — episode, scene, fingerprint, pair_id, отсутствие единиц новее cutoff в train/val/test. Результат: `pass=true`.

### 1.3.3 Фактические артефакты

| Артефакт | Значение |
|---|---|
| Units | 57 793 |
| Candidate pairs | 2 813 |
| Positive | 1 150 (350 + 300 + 300 + 200) |
| Hard negative | 1 213 |
| Easy negative | 450 |
| Train / val / test | 1 263 / 158 / 158 |
| Temporal test | 914 |
| Leakage | PASS |
| Gold Set | 0 |
| Review log | отсутствует |

Распределение hard negatives: `same_profanity_different_semantics` 250, `same_callsign_different_context` 250, `same_domain_different_event` 250, `negation_conflict` 250, `same_word_different_meaning` 200, `same_event_word_different_status` 13. Последний подкласс до цели не добрал — это видно в отчёте и не скрывается.

### 1.3.4 Что реализовано, а что нет

**Реализовано:**

- canonical reader с проверкой версии контракта;
- units, pairs, splits, leakage report, dataset report, samples;
- review queue: accept / reject / edit → отдельный Gold Set с `human_validated=true`, `reviewer_decision`, `final_gold`, версионированием;
- локальный FastAPI для просмотра и review;
- invariant-тесты границы проекта.

**Не реализовано:**

- обучение и fine-tuning;
- benchmark;
- Gold Set (0 пар);
- фактическое использование review API (артефактов review нет);
- `models/adapter.py`, на который ссылается `model-check` (Milestone 2);
- model artifact bundle для `static-moov`;
- LLM-генерация пар и error analyzer;
- dashboard UI.

`pyproject.toml` объявляет optional extra `train` (torch, transformers, sentence-transformers, scikit-learn, scipy), но **кода обучения нет**. Это заявленная зависимость, а не реализованный pipeline. README прямо фиксирует Milestone 2–6 как «не начато».

**Вывод:** Factory — это **data-preparation system + human-review workflow + data contract**, а не «dataset, training, benchmark», как обещает описание пакета. Для портфолио это сильная история data/ML engineering, но не история обучения модели.

---

## 1.4 Radio Embedding Encoder (`profanity_fuck`)

Путь: `/home/nik/work/my/militar/profanity_fuck`

### 1.4.1 Корпус и единицы

Encoder — самостоятельный экспериментальный контур. Он не читает canonical contract и не импортирует Factory.

```
5 исходных таблиц
   ▼
parse.py (stage1_load + stage2_clean)
   ▼
episodes + turns + contextual units (19 072)
   ▼
pair_generation.py + hard_negatives.py (25 898)
   ▼
split.py (train/val/test + temporal)
   ▼
train/ (sentence-transformers)
   ▼
benchmark/ + eval/ (benchmark v2)
   ▼
experiments/{baseline, exp_001_e1_w0, exp_002_e4_w0}
```

Сохранены: corpus report, dataset manifest, pairs report, leakage check, gold candidates, benchmark audit, per-experiment metrics и error analysis.

### 1.4.2 Пары и hard negatives

| Тип | Количество |
|---|---|
| SAME_CONTEXT | 14 500 |
| SAME_EPISODE | 6 193 |
| SEMANTIC_SIMILAR | 2 394 |
| HARD_NEGATIVE | 1 811 |
| UNRELATED | 1 000 |
| **Всего** | **25 898** |

Positives 23 087, negatives 2 811. Hard negatives: `very_hard_near_duplicate` 211, `same_profanity_different_semantics` 1 600.

Важное отличие от Factory: **SAME_EVENT_CONTEXT не генерируется**. В коде прямо зафиксировано: без подтверждённой событийной кластеризации событие не считается установленным, а внешний LLM запрещён. Factory, наоборот, генерирует 300 SAME_EVENT_CONTEXT эвристически. Это ещё один аргумент, что датасеты не эквивалентны.

### 1.4.3 Splits

| Split | Пар |
|---|---|
| Train | 18 024 |
| Validation | 811 |
| Test | 1 293 |
| Temporal test | 3 859 |

Leakage check: 0 blocking, 14 warnings типа `near_identical_text`. Warning не блокирует обучение, но означает, что в test есть почти одинаковые тексты; это ограничение качества оценки, а не «полная чистота».

### 1.4.4 Обучение

| Параметр | Значение |
|---|---|
| Base model | `DeepPavlov/distilrubert-base-cased-conversational` |
| Подход | sentence-transformers, contrastive fine-tuning |
| Loss | `MultipleNegativesRankingLoss` (scale=20, triplet mode) |
| Context window | `w0` (только turn) |
| Epochs | 2 |
| Batch size | 8 |
| Learning rate | 2e-5 |
| Train pairs | 1 500 |
| Max sequence length | 128 |
| Seed | 42 |
| E1 | `use_hard_negatives=false` |
| E4 | `use_hard_negatives=true` |

Обучение CPU-only: ~1 195 s для E1 и ~1 319 s для E4. Это объясняет, почему 1 500 пар и 2 эпохи — не «маленький датасет», а бюджет эксперимента на доступном железе.

### 1.4.5 Benchmark v2: что именно измеряется

Benchmark v2 сознательно разделяет три разные задачи, которые нельзя конвертировать друг в друга:

1. **semantic_similarity** — близость смысла;
2. **same_event** — принадлежность к одному подтверждённому событию;
3. **same_episode** — принадлежность к одной сцене/эпизоду.

Дополнительно: `duplicate_robustness` (точные дубликаты должны иметь similarity ≈ 1), `near_duplicate`, `hard_negative`.

Это методологически сильное решение: SAME_CONTEXT/SAME_EPISODE не считаются semantic positives, а точный дубликат не считается hard negative. Но у него есть цена: в текущем Gold Set **нет ни одного semantic positive**, поэтому основная задача не измеряется.

Фактическое наполнение 600 gold candidates:

| Bucket | Количество |
|---|---|
| duplicate_robustness | 204 |
| same_episode | 242 |
| semantic_negative | 90 |
| hard_negative | 62 |
| near_duplicate | 2 |
| semantic_positive | 0 |
| same_event | 0 |

Все 600 имеют `validation_status=pending`, `human_validated=false`. Benchmark v2 — `reviewed=false`.

### 1.4.6 Результаты: что можно и что нельзя утверждать

**Устаревший benchmark v1** (`metrics.obsolete.json`, `similarity_all/spearman`):

| Модель | Spearman |
|---|---|
| baseline | 0.219 |
| E1 (без hard negatives) | 0.439 |
| E4 (с hard negatives) | 0.454 |

Эти цифры **нельзя** использовать как актуальный результат: benchmark v1 был признан методологически неверным (смешивал задачи), а файлы помечены как obsolete.

**Benchmark v2, semantic ranking:** `n_pos=0`, `n_neg=152`. Ранжирование semantic positives невозможно.

**Proxy separation** (positive proxies = duplicates/near-duplicates, negatives = semantic negative + hard negative):

| Модель | mean sim pos | mean sim neg | margin | Spearman |
|---|---|---|---|---|
| baseline | 0.9959 | 0.5062 | 0.4897 | 0.8617 |
| E1 | 0.9956 | 0.5862 | 0.4094 | 0.8637 |
| E4 | 0.9948 | 0.5589 | 0.4359 | 0.8605 |

**Hard-negative задача (n=62):**

| Модель | mean HN sim | HN margin |
|---|---|---|
| baseline | 0.538 | 0.458 |
| E1 | 0.635 | 0.360 |
| E4 | 0.603 | 0.392 |

**Same-episode (n=242, это НЕ semantic similarity):**

| Модель | mean sim |
|---|---|
| baseline | 0.549 |
| E1 | 0.671 |
| E4 | 0.648 |

**Честная интерпретация:**

- Fine-tuning заметно сдвинул пространство: same-episode и hard-negative пары стали ближе.
- Но margin между «дубликатами» и «негативами» на v2 **уменьшился**, а не вырос.
- Semantic quality не измерен вообще, потому что semantic positives = 0.
- E4 с hard negatives не дал устойчивого выигрыша над E1 на v2; на obsolete v1 E4 был чуть выше E1, но это obsolete.
- Следовательно, корректная формулировка: **«построен и обучен экспериментальный контур; на валидированном benchmark прирост semantic-качества не подтверждён»**, а не «улучшили модель с 0.219 до 0.439».

---

## 1.5 Связь между проектами: окончательная схема

```
                         ┌──────────────────────────────┐
                         │ static-moov                  │
                         │ (независимый analytics)      │
                         │ владелец output_v2/          │
                         └──────────────┬───────────────┘
                                        │ canonical contract, read-only
                                        ▼
                         ┌──────────────────────────────┐
                         │ Radio Embedding Factory      │
                         │ dataset + pairs + splits     │
                         │ + review + reports           │
                         │ обучение: НЕ реализовано     │
                         └──────────────────────────────┘

                         ┌──────────────────────────────┐
                         │ Radio Embedding Encoder      │
                         │ (profanity_fuck)             │
                         │ own 5 sources → corpus →     │
                         │ pairs → train → benchmark    │
                         └──────────────────────────────┘
```

Стрелки между Factory и Encoder **нет**. Общая только задача и предметная область.

| Аспект | Factory | Encoder |
|---|---|---|
| Вход | canonical `output_v2` (7 источников) | 5 собственных таблиц |
| Парсинг | нет, читает контракт | собственный stage1/stage2 |
| Нормализация | агрессивная, `ё → е`, пунктуация | мягкая, lower + whitespace, `нрзб` сохраняется |
| SAME_EVENT_CONTEXT | 300, эвристически | 0, сознательно не генерируется |
| Splits | 1 263 / 158 / 158 + 914 | 18 024 / 811 / 1 293 + 3 859 |
| Review | реализован, не использован | 600 candidates, все pending |
| Обучение | нет | да, E1/E4 |
| Benchmark | нет | v2, `reviewed=false` |
| Метрики | нет | v1 obsolete; v2 без semantic positives |

**Итог:** Factory и Encoder надо описывать как два независимых проекта одного направления. Внутри портфолио — связанная narrative, но не «единая система» и не «Factory подготовил данные для Encoder».

---

## 1.6 Технологии и собственные инженерные решения

### ML / NLP

- Sentence-transformers, PyTorch, Hugging Face Transformers.
- Contrastive learning: `MultipleNegativesRankingLoss`, triplet mode с hard negatives.
- Domain-specific hard-negative mining: лексические коллизии, отрицания, мат, ASR-искажения, near-duplicates.
- Weak supervision: episode/scene/metadata как источники candidate relations, а не gold labels.
- Benchmark design: разделение semantic similarity / same-event / same-episode; duplicate robustness; leakage audit.
- Retrieval/similarity метрики: Spearman, Pearson, Kendall, margin, false-similarity rate, accuracy at optimal threshold.
- Temporal holdout и group-aware split.

### Data engineering

- Versioned canonical artifact contract с MAJOR-проверкой.
- Детерминированный parsing без LLM.
- Дедупликация, консервативное извлечение реплик, сохранение `no_turns_detected`.
- Union-find для компонентов связности при split.
- Distinctive-fingerprint leakage detection.
- Human-in-the-loop review с версионированием решений.
- Воспроизводимость: source hashes, dataset version, experiment configs, package versions.

### Собственные алгоритмы, которые стоит называть

1. **Deterministic pair mining с целевыми квотами и bucket-тегами** (Factory).
2. **Group-aware split по компонентам связности эпизодов + temporal holdout** (Factory).
3. **Distinctive-fingerprint leakage check** (Factory).
4. **Разделение benchmark на независимые задачи вместо одной similarity-разметки** (Encoder).
5. **Hard-negative классы, включая same_profanity_different_semantics** (Encoder).
6. **Консервативный parser, который не режет текст при неуверенности** (Encoder).

---

## 1.7 Результаты и ограничения

### Factory

**Сильные стороны:**

- чёткий data contract и границы проекта;
- воспроизводимый pipeline;
- leakage-safe splits;
- review workflow и Gold Set;
- локальный API и отчётность;
- invariant-тесты, запрещающие обход границ.

**Ограничения:**

- обучение и benchmark отсутствуют;
- Gold Set пуст, review API не использовался;
- SAME_EVENT_CONTEXT и часть hard negatives — эвристики, не подтверждённые события;
- `same_event_word_different_status` добрал только 13 из 200;
- 56 734 из 57 793 units имеют unresolved speaker attribution — данные шумные;
- один коммит, нет истории развития.

### Encoder

**Сильные стороны:**

- полный контур: corpus → pairs → splits → train → benchmark → eval;
- честная методология benchmark v2;
- собственный hard-negative mining;
- сохранённые конфиги, метрики, error analysis;
- local-only инвариант.

**Ограничения:**

- benchmark v2 не прошёл human review;
- semantic positives = 0, поэтому главная метрика не измерена;
- 62 hard-negative примера — слишком мало для устойчивых выводов;
- только один hard-negative класс в benchmark;
- same_event = 0;
- leakage warnings (14 near-identical) не блокируют test;
- обучение на 1 500 парах, 2 эпохи, CPU — результат не масштабирован;
- git отсутствует, датировка и авторство по файлам недоказуемы;
- путь модели в `metrics.json._meta.model` указывает на `/home/nik/work/my/миллитар/profanity_fuck/`, тогда как репозиторий находится по пути `/home/nik/work/my/militar/profanity_fuck/` — benchmark запускался на другой машине или под другим именем каталога; артефакты относятся к другому окружению;
- E4 не показал устойчивого преимущества над E1 на v2.

---

## 1.8 Как представлять в портфолио и CV

### Правильная рамка

> «Два проекта одного ML-направления: подготовка доменного датасета с human review и контрастом качества, и экспериментальный контур contrastive fine-tuning с методологически строгим benchmark».

Не «единый pipeline» и не «Factory обучил Encoder».

### Factory — карточка проекта

**Название:** Radio Embedding Factory.  
**Роль:** Data/ML Engineer.  
**Суть:** canonical data contract, детерминированный mining пар, leakage-safe splits, review workflow, локальный API.

**CV-буллеты:**

- Спроектировал read-only canonical-контракт между analytics- и ML-проектами; исключил повторный парсинг и дрейф схемы.
- Реализовал детерминированный mining positive/hard/easy пар и group-aware split с temporal holdout; автоматический leakage audit по эпизодам, сценам, fingerprint и pair_id.
- Построил human-in-the-loop review с версионируемым Gold Set и локальным FastAPI-интерфейсом.

**Не писать:** «обучил модель», «fine-tuning baseline», «928 тестов» (это не Factory).

### Encoder — карточка проекта

**Название:** Radio Embedding Encoder (`profanity_fuck`).  
**Роль:** ML Engineer.  
**Суть:** contrastive fine-tuning русскоязычного conversational encoder, domain hard negatives, benchmark v2 с разделением задач и leakage audit.

**CV-буллеты:**

- Дообучил `distilrubert-base-cased-conversational` через `MultipleNegativesRankingLoss` с domain-specific hard negatives (мат, отрицания, лексические коллизии, near-duplicates).
- Спроектировал benchmark, разделяющий semantic similarity, same-event и same-episode, с duplicate robustness и leakage audit.
- Построил воспроизводимый экспериментальный контур: corpus → pairs → splits → train → eval → error analysis.

**Осторожная формулировка результата:**

> «На устаревшем benchmark v1 наблюдался рост Spearman 0.219 → 0.439; после пересмотра методологии (v2) выяснилось, что semantic positives отсутствуют, поэтому прирост semantic-качества не подтверждён. Работа переведена в режим сбора human-validated benchmark».

Это сильнее, чем громкая цифра: показывает методологическую зрелость.

### Общая narrative для интервью

1. Задача: шумный разговорный русский, сленг, мат, ASR-ошибки; обычные embedding-модели плохо разделяют смысл и «похожесть».
2. Factory: как правильно построить данные и не допустить leakage.
3. Encoder: как обучать и как честно измерять.
4. Урок: сначала benchmark и разметка, потом fine-tuning; иначе оптимизируешь не то.

---

# Часть 2. AI Event Assistant

Путь: `/home/nik/work/expoplatform/ai-event-assistant`  
Jira: EP-42404. Период git: 2026-04-29 — 2026-09-02.  
**Роль:** пользователь подтверждает, что был единственным AI Engineer на ExpoPlatform и отвечал за AI/ML-направление. В отчёте роль описывается через архитектуру, выбор моделей/библиотек, интеграцию и технический контроль, а не через количество коммитов.

---

## 2.1 Executive Overview

AI Event Assistant — гостевой чат-ассистент для участников выставок и мероприятий. Пользователь задаёт вопрос на естественном языке («что интересного сегодня», «кто из спикеров говорит про X», «покажи мои рекомендации»), а система отвечает по **live-данным конкретного tenant/event**.

Ключевая особенность: ассистент **не генерирует SQL и не импровизирует с доступом**. LLM понимает запрос и извлекает оси (класс намерения, сущности, фильтры, ссылки на предыдущие результаты), а маршрутизацию, сборку Query Spec, SQL, проверку доступа и рендеринг значений выполняет детерминированный код. Модель отвечает за язык, но не за права, не за арифметику и не за выбор данных.

Продуктовая ценность:

- единый интерфейс к данным события (сессии, спикеры, экспоненты, продукты, новости, группы, спонсоры, посетители, exhibitor events);
- персонализация через отдельный Recommendation Service;
- multi-tenant изоляция;
- потоковый ответ (SSE), чтобы интерфейс не выглядел зависшим.

Технически это не «чат с RAG по документам». Это **SQL-first ассистент по операционным базам клиентов** плюс отдельный рекомендательный сервис и заглушки для RAG/Calendar.

---

## 2.2 Architecture

### Компоненты

```
Клиент (chat widget)
   │ HTTPS / SSE
   ▼
FastAPI (api/app.py, api/routes.py)
   ├── auth/            tenant resolution, OAuth lookup
   ├── session/         in-memory session registry, event timezone
   ├── db/              per-tenant asyncpg pools, schema introspection
   ├── graph/           LangGraph StateGraph + AsyncPostgresSaver
   │     ├── classify   LLM: rewrite + intents
   │     ├── route      deterministic: Query Spec
   │     ├── tool       SQL / recommender / stubs
   │     └── format     LLM: compose answer
   ├── sql/             registry, builder, access validation, execution
   ├── recommender/     AMQP client, prefetch, correlation-id routing
   ├── storage/         turn log + migrations
   └── observability/   startup diagnostics, per-turn trace
   │
   ├── PostgreSQL (checkpointer sidecar / RDS in target production)
   ├── client DBs (per tenant, read-only queries)
   ├── Amazon MQ (recommender)
   └── OpenAI API (GPT-4o-mini)
```

### Multi-tenancy

- Tenant определяется по origin-format URL: сначала body, затем `Origin` header.
- OAuth-токен проверяется в клиентской БД (`public.oauth_tokens`).
- Результат auth: `tenant`, `db_name`, `account_id`, `client_id`, `scope`.
- Пулы подключений ключуются по `db_name`, а не по tenant: auth и entity queries одного клиента делят один пул.
- Идентичность (tenant/account/event) **не хранится в checkpoint state**: она заново выводится из аутентифицированной сессии на каждом ходе. Это защита от stale checkpoint.

### Граф

```
START → classify → route → tool → route → ... → format → END
```

- `classify` — один LLM-вызов: переписывает запрос в самодостаточный и возвращает до трёх intent-объектов.
- `route` — чистый код, без LLM.
- `tool` — один узел на все маршруты; внутри `execute` диспетчеризует SQL / recommender / stub / meta.
- `format` — один LLM-вызов на весь ход, даже если выполнилось три intent.
- Цикл ограничен кодом (`MAX_INTENTS=3`), а не решением модели.

Разделение `route` и `tool` сделано специально: checkpoint пишется на границах узлов, поэтому прерывание посреди запроса не теряет уже принятое решение и не переклассифицирует сообщение.

---

## 2.3 AI/LLM Architecture

### Модель и режим

- `gpt-4o-mini` через `langchain-openai`.
- `temperature=0`, `seed=42`, timeout 30 s, `sdk_retries=0`, `json_retries=1`.
- JSON mode с **собственным парсером**: невалидный JSON → один повтор → `IntentUnreadable` → fallback.
- История — последние 10 сообщений, рендерится в текст; окно применяется на чтение, не на запись.
- `langchain-openai` выбран в том числе для будущей замены `ChatOpenAI → ChatOllama` без переписывания адаптера. Это зафиксировано в комментарии к зависимостям; полноценная локальная модель не реализована.

### Шесть классов намерения

| Класс | Смысл | Статус |
|---|---|---|
| 1 | product info → RAG | заглушка |
| 2 | browse what is available | активен |
| 3 | personal recommendation | активен |
| 4 | add to calendar | заглушка |
| 5 | details of a specific entity | активен |
| 6 | about the conversation/assistant | активен, без инструмента |

Класс 6 появился не «для полноты»: до него вопрос «почему я не вижу всех?» попадал в класс 1 и получал ответ RAG-заглушки, хотя ответ был в состоянии сессии.

### Девять сущностей

Visitor, Exhibitor, Speaker, Sponsor, News, Session, ExhibitorEvent, Group, Product.

Соответствие трёх словарей (Recommender dict key, SQL registry name, человеческий label) выводится из `sql.registry.REGISTRY`, а не из второй рукописной таблицы. Это защита от дрейфа, при котором пустой список выглядит как «данных нет».

### Что именно извлекает LLM

`Intent`:

- `intent_class` 1–6;
- `entities` — из закрытого списка девяти;
- `filters` — время, день, время дня, тема и т.п.;
- `referents` — **позиции**, а не ID: `last_turn`, `intent_1..3` + position;
- `sort` — `time`, `name`, `recent`, `popular`;
- `continuation` — «покажи ещё»;
- `meta_kind` — для класса 6;
- `confidence`, `missing_slots`.

**ID никогда не передаются в промпт и не возвращаются моделью.** Модель говорит «второй из предыдущего списка», код разрешает позицию в `shown_ids`. Это одновременно снижает утечку прав и убирает галлюцинации идентификаторов.

### Валидация и восстановление

Два разных класса ошибок:

- **Unreadable** — не JSON/не тот envelope → fallback.
- **Invalid** — JSON корректный, но класс вне 1..6, неизвестная сущность, referent в пустоту → уточняющий вопрос.

Ничего не отбрасывается молча: потерянный фильтр — это потерянное ограничение пользователя.

### Уточнения и незавершённые цепочки

- При `confidence < 0.75` или нехватке слотов — clarification.
- До двух раундов уточнений, затем fallback.
- Если в ходе было три intent и цепочка прервалась, остаток сохраняется в `pending.intents`; следующее сообщение продолжает, а не начинает заново.
- Ответ на уточнение классифицируется как продолжение уже понятого intent, а не как новый запрос.

### Grounding

- Все значения, которые попадут в ответ (время, количество, названия), рендерятся в коде **до** промпта.
- Проверка grounding — literal containment отрендеренных значений + сверка заявленного количества с фактическим.
- Нарушение **логируется, но не блокирует ответ**: ложное срабатывание дороже, чем строка в логе; во время ручного тестирования это основной способ заметить выдумку.
- Статические тексты (заглушка, clarification, fallback) **не проходят через модель**: иначе модель может смягчить «не подключено» до «я не могу помочь».

### Чего в AI-части нет

- Нет text-to-SQL и нет LLM-генерации SQL.
- Нет векторного RAG в runtime (RAG — заглушка).
- Нет Calendar-интеграции (заглушка).
- Нет автоматического выбора инструмента моделью: маршрут выбирает код.

---

## 2.4 Data Flow

### Открытие сессии: `POST /chat/session`

1. `authenticate`: tenant из body/Origin → клиентская БД → проверка OAuth-токена.
2. Ошибки различаются: `unknown_client` 401, `invalid_token` 401, `backend_error` 503 (fail-closed).
3. Создаётся in-memory `Session`: tenant, db_name, event_id, account_id, thread_key, hash токена.
4. Резолвится timezone события (один индексированный запрос; не в фоне, чтобы не гоняться с первым сообщением).
5. Запускается prefetch `entity_ids_dict` из Recommendation Service — пока пользователь печатает.
6. Возвращаются `session_id`, `thread_id`, `dict_status`.

### Ход: `POST /chat`

1. Сессия ищется по `session_id`; истёкшая → 404.
2. Токен сравнивается с хешем, которым сессия была открыта, constant-time (`hmac.compare_digest`). Иначе 401.
3. `turn_id` — идемпотентность: повторный запрос возвращает сохранённый ответ, а не выполняет ход заново.
4. Блокировка на thread: параллельные ходы сериализуются, timeout 60 s.
5. Запускается SSE-стрим.

### Внутри графа

1. `classify` — один LLM-вызов; при `pending intents` — продолжение без повторной классификации.
2. `route` — сборка Query Spec:
   - класс 2/5: `allowed_ids` = весь dict;
   - класс 3: `allowed_ids` = non-zero head of ranked (пользователь просит выбрать, нулевой score = «разрешено, но не рекомендовано»);
   - фильтры нормализуются, timezone применяется кодом;
   - неизвестная сущность/неподдерживаемый фильтр → clarification.
3. `tool`:
   - SQL: `run_query` / `run_count` / `run_distribution`;
   - recommender: prefetch dict / ranking;
   - stub: RAG/Calendar;
   - meta: ответ из состояния.
4. `should_continue`: ошибка, вопрос или пустой результат завершают цепочку; остаток — в `pending`.
5. `format` — один LLM-вызов; значения уже отрендерены; grounding-check; `last_turn` пишется **до** начала стрима, чтобы обрыв SSE не потерял контекст.

### SSE

События: `stage` (captions), `token`, `error`, `done`; при `debug.frames=true` — `debug`. При повторном `turn_id` — replay сохранённого ответа.

---

## 2.5 Backend

| Модуль | Ответственность |
|---|---|
| `api/app.py` | lifespan: логирование до загрузки секретов, graph, recommender, pools, migrations |
| `api/routes.py` | session/chat/health/diagnostics, SSE, turn orchestration |
| `api/sse.py` | форматирование событий |
| `auth/tenants.py` | tenant из origin/body |
| `auth/tokens.py` | OAuth lookup, outcomes, token hash |
| `db/pool.py` | per-database pools: lazy, single-flight, LRU, idle TTL, global budget |
| `db/capabilities.py` | интроспекция схемы с кэшем |
| `session/registry.py` | in-memory sessions, TTL, dict status, locks |
| `session/event_time.py` | timezone события |
| `graph/*` | state, build, nodes |
| `orchestrator/*` | classify, intents, entities, router, filters, execute, present, grounding |
| `sql/*` | registry, builder, access, module, display, errors, normalise |
| `recommender/*` | client, transport, consumer, models, prefetch, failures, diagnostics |
| `storage/*` | turn log, migrations |
| `observability/*` | startup diagnostics, per-turn trace |

### API

- `POST /chat/session`
- `POST /chat` (SSE)
- `GET /health`
- `GET /health/detail` — включает причину недоступности recommender
- `POST /diagnostics/recommender` — реальный fetch по требованию
- `GET /` — chat UI

### Обработка ошибок

- Auth fail-closed.
- Pool budget exceeded — явная ошибка, не тихое переполнение.
- SQL statement timeout 10 s; query limits.
- Recommender failure **не фатален**: сервис стартует, `dict_status=disabled`, ответы без рекомендаций.
- Turn log пишется после ответа и глотает свои ошибки: аналитика не должна ломать ход.
- Ошибка форматирования не теряет уже полученные строки: fallback — plain-рендер.

---

## 2.6 Database and State Management

### Checkpointer

- `AsyncPostgresSaver` из `langgraph-checkpoint-postgres`, один на процесс.
- DSN: `CHECKPOINTER_DSN` или сборка из `POSTGRES_*`.
- Если DSN нет — граф компилируется **без persistence**: сервис работает, `/health` зелёный, но `last_turn`/`pending` не переживают ход. Это задокументированный silent failure, поэтому имена env-переменных проверяются тестом.
- State: `messages`, `last_turn`, `pending`, рабочее множество хода (`rewritten_query`, `intents`, `intent_index`, `decision`, `results`).
- Идентичность в state **не хранится**.
- `entity_ids_dict` передаётся через `config`, не через state: иначе он checkpointed бы 4–5 раз за ход.

### Turn log

Отдельная таблица `turns`:

- tenant, event_id, account_id, thread_id, turn_id;
- message, rewritten_query, intents JSONB, intent_classes, confidence_min;
- tool_calls, returned, filtered_out;
- outcome (`ok`, `clarification`, `fallback`, `error`), error_code/detail;
- latency_total/llm/tool.

Индексы: `(event_id, created_at DESC)`, `(tenant, created_at DESC)`, GIN по `intent_classes`. Это аналитика продуктовых вопросов, а не восстановление диалога.

### Tenant isolation

- Auth и пулы — по клиентской БД.
- SQL scope: `event_id` + `allowed_ids` обязательны.
- Связанные сущности (спикеры сессии, экспонент продукта) проверяются отдельно через `access.apply`: SQL не может ограничить то, что приходит через relation.
- `filtered_out` позволяет отличить «нет данных» от «есть, но недоступно».

### Ограничение

В ECS task definition checkpointer — это sidecar `postgres:16-alpine` **без volume**. История теряется при каждом replacement/deploy. Для production нужен RDS + `CHECKPOINTER_DSN`. Это прямо признано в `aws/README.md`.

---

## 2.7 Messaging and Streaming

### AMQP

- `aio-pika`, Amazon MQ, TLS 5671, `ECDHE+AESGCM:!ECDSA`, проверка сертификата включена.
- Один robust connection + channel на процесс.
- Request queue: `inference-requests`.
- Response: по умолчанию **exclusive auto-delete reply queue** на процесс, `reply_to` в сообщении, `correlation_id` → `asyncio.Future`.
- Shared-queue режим сохранён как fallback, но по умолчанию выключен: постоянный consumer на общей очереди конкурировал бы с чужими consumer'ами.
- Prefetch: dict запрашивается сразу после открытия сессии.
- Failure taxonomy: `no_credentials`, `dns`, `timeout`, `refused`, `auth`, `tls`, `queue_missing`, `unknown`. Для каждой — свой владелец и действие. Это сделано потому, что «connection timed out» одинаково выглядит для четырёх разных проблем.
- Таймауты: connect 10 s, fetch 15 s.
- Обрыв соединения fail-all'ит ожидающие future, чтобы caller получил ошибку, а не висел до своего timeout.

### SSE

- `StreamingResponse`, `text/event-stream`, `Cache-Control: no-cache`, `X-Accel-Buffering: no`.
- Стадии: «Fetching event data...», «Personalising for you...» и т.д.
- Токены идут по мере генерации.
- `done` содержит session_id/turn_id; при replay — `replayed=true`.
- `last_turn` сохраняется до стрима: обрыв соединения стоит пользователю текста, но не контекста.

---

## 2.8 AWS Infrastructure и deployment status

### Что реально есть в репозитории

| Компонент | Факт |
|---|---|
| ECS Fargate | task definition: app container 512 CPU / 1024 MB + Postgres sidecar |
| ECR | образ `ai-event-assistant`, теги commit SHA и `latest` |
| ALB | manual setup: target group, listener, health check; DNS/ARN в репозитории отсутствуют |
| CloudWatch | `awslogs` driver для обоих контейнеров |
| Secrets Manager | секреты читаются в runtime через task role; в task definition их нет |
| VPC / security groups | настраиваются на ECS service, не в task definition; AMQP-брокер приватный |
| PostgreSQL | sidecar для checkpointer; без volume |
| Terraform | **отсутствует** |
| Bitbucket Pipelines | сборка, тесты, deploy, smoke test |

### Environment

В `aws/ecs-task-definition.json`:

- `ENVIRONMENT=production`
- `AUTH_MODE=token`
- `RECOMMENDER_CLIENT=amqp`
- `DEBUG_FRAMES=true`
- `LOG_LEVEL=INFO`

Секреты (client DB, broker credentials, OpenAI key) в task definition не хранятся; они приходят из Secrets Manager.

### Deployment status: что подтверждено

**Dev:**

- операционный лог `doc/EP-42404_STATUS.md` фиксирует сборку `274e230`, ручное тестирование на dev ALB и 928 тестов;
- commit `274e230` существует (2026-08-31);
- пайплайн деплоит только с ветки `dev`;
- post-deploy verify и health check встроены.

**Production:**

- пользователь подтверждает production deployment;
- `ENVIRONMENT=production` в task definition;
- commit `5f4c8cb` (2026-08-26): «mark the broker blocker resolved — confirmed connected in prod logs»;
- `aws/README.md` обсуждает production-ограничение checkpointer sidecar, то есть production-контекст реален;
- при этом имена cluster/service задаются переменными `ECS_CLUSTER`/`ECS_SERVICE` и в репозитории не зафиксированы, поэтому из кода нельзя независимо восстановить, какой именно service был production.

**Корректная формулировка:** «Сервис был развёрнут в dev и доведён до production; production-деплой подтверждён пользователем и косвенными свидетельствами (production-конфигурация task definition, подтверждённое подключение к production-брокеру). Топология production в репозитории не хранится».

### Ограничения инфраструктуры

- Нет IaC: ручные шаги и скрипты, нет Terraform.
- Нет RDS: sidecar без volume.
- Нет HTTPS в manual setup (помечено как следующий шаг).
- Нет autoscaling/нагрузочных данных.
- `DEBUG_FRAMES=true` в production task definition — потенциально лишняя диагностическая поверхность; это наблюдение, а не доказательство инцидента.

---

## 2.9 CI/CD

`bitbucket-pipelines.yml`:

1. **Test** — Python 3.12, PostgreSQL 16 service, `pytest` с coverage по всем модулям. Postgres-сервис поднят не «для галочки»: SQL-модуль проверяется против реальной схемы, потому что mock одинаково принимает незакавыченное reserved word, mixed-case колонку и неверный тип параметра.
2. **Validate deploy config** — проверяет наличие AWS/ECR/ECS/ALB переменных.
3. **Refuse outside dev** — деплой только с `dev`; иначе fail. Это защита от «ручной pipeline на другой ветке».
4. **Build & Push** — Docker build с `APP_BUILD_SHA`, push в ECR с тегами commit и `latest`.
5. **Deploy ECS** — читает текущий task definition, подставляет image commit-tag, сохраняет роли, регистрирует новую revision, обновляет service, ждёт stable.
6. **Smoke test** — health check по ALB.
7. **Force new deployment** — отдельный шаг для применения изменённого секрета без пересборки.
8. **Post-deploy verify** — проверка recommender.

Историческая проблема: AWS CLI распаковывался в `aws/`, конфликтовал с каталогом репозитория и ломал деплой. Исправлено распаковкой вне clone. Это хороший пример «деплой зелёный, а команда не выполнилась».

---

## 2.10 Testing and Reliability

### Уровни

- Unit: auth, intents, router, filters, grounding, SQL builder/registry/access, recommender models/transport, pool, session, config.
- Integration: chat flow, storage against real Postgres, SQL against real Postgres, thread/token.
- Fixtures: `tenant_schema.sql`, `golden_queries.sql`.
- Startup diagnostics tests.
- Нет load/performance tests; нет chaos tests.

### Цифры

| Метрика | Значение |
|---|---|
| Test-файлов | 39 |
| Test-функций | 704 |
| `@pytest.mark.parametrize` | 53 |
| «928 тестов» | из операционного лога для сборки `274e230` |

**Что означает 928:** это число собранных тестовых случаев (с учётом параметризации), зафиксированное в статус-логе. Это не 928 отдельных test-функций. В этом проходе `pytest --collect-only` не запускался (pytest не установлен в окружении), поэтому точный пересчёт не выполнялся. Для CV безопасно писать «39 test-файлов; по операционному логу — 928 собранных тестов».

### Reliability-механики

- fail-closed auth;
- pool budget и idle TTL;
- statement/connect/fetch timeouts;
- graceful degradation при недоступном recommender;
- `/health/detail` с классифицированной причиной;
- классификация ошибок брокера;
- идемпотентность `turn_id` и replay;
- сериализация ходов;
- turn log с write timeout и проглатыванием ошибок;
- checkpoint на границах узлов;
- grounding warning;
- startup logging до загрузки секретов (иначе успешная загрузка не оставляла следов).

### Слабое место тестов

`tests/unit/test_recommender_transport.py` заменял `aio_pika.connect_robust`, поэтому проверял, **что мы отправили**, а не **что библиотека сделала**. Из-за этого TLS-баг с `server_hostname` жил до проверки на живом брокере. Это честный урок: mock на границе библиотеки не доказывает её поведение.

---

## 2.11 Key Engineering Decisions

| # | Проблема | Решение | Альтернативы | Ограничение |
|---|---|---|---|---|
| 1 | LLM генерирует SQL → риск ошибок и обхода прав | SQL-first: LLM извлекает оси, код строит Query Spec | text-to-SQL, SQL agent с self-correction | меньше гибкости для нестандартных вопросов |
| 2 | ID в промпте → утечка и галлюцинации | ID не передаются; referents — позиции в `shown_ids` | передавать ID как текст | сложнее отлаживать, нужен `shown_ids` |
| 3 | Модель может «уговорить» routing | routing — чистые функции, без LLM | LLM-router / tool-calling | больше кода на каждый новый intent |
| 4 | SQL без обязательного scope | `event_id` + `allowed_ids` обязательны; parameterized | фильтрация после запроса | нужен точный registry |
| 5 | Relations обходят scope | `access.apply` пересекает связанные ID с их bucket | доверять SQL | нужен корректный `scope_type` |
| 6 | LLM врёт в арифметике/timezone | значения рендерятся кодом до промпта | просить модель быть аккуратной | модель не форматирует числа |
| 7 | Обрыв SSE теряет контекст | `last_turn` пишется до стрима | писать после `done` | при обрыве теряется текст, не контекст |
| 8 | Прерывание хода переклассифицирует запрос | checkpoint между `route` и `tool` | один большой node | больше узлов |
| 9 | Много tenant'ов → утечка соединений | lazy pools + single-flight + LRU + idle TTL + budget | pool на tenant, без лимита | глобальный бюджет нужно тюнить |
| 10 | Общая response queue конкурирует с чужими consumer'ами | exclusive reply queue + correlation_id | shared queue + basic_get | зависит от поддержки `reply_to` |
| 11 | Один dependency не должен ронять сервис | recommender failure не фатален | fail-fast | «зелёный» deploy без рекомендаций |
| 12 | Нет IaC | manual ECS/ALB/ECR + pipelines | Terraform | воспроизводимость и аудит ниже |

**Пометка:** причины в таблице взяты из кода, docstring'ов и документации. Где причина не зафиксирована (например, выбор именно GPT-4o-mini или ECS Fargate), она не додумывается.

---

## 2.12 Challenges and Solutions

| Проблема | Симптом | Решение | Урок |
|---|---|---|---|
| Speaker disclosure hole | Спикеры сессии отдавались без проверки bucket | `Speaker.scope_type` восстановлен; relation проверяется как остальные | «нет типа» — не «нет ограничения»; stale checkout дал реальную дыру |
| TLS `server_hostname` | `CERTIFICATE_VERIFY_FAILED: IP address mismatch` | dial hostname + happy eyeballs; не pre-resolve в IP | mock на `aio_pika` проверял отправку, не поведение |
| `available=0` на dict route | Модель говорила «ничего нет», хотя данные были | различать «нет доступа» и «нет данных»; не отдавать пустой dict как факт | пустой список — опасный сигнал |
| Broker credentials | Ошибка выглядела как сеть | failure taxonomy: `auth`/`tls`/`timeout`/`dns` | «timed out» не всегда сеть |
| Deploy AWS CLI | `aws: command not found` | распаковка вне clone | деплой может быть зелёным, а шаг — не выполненным |
| JSON от LLM | невалидный/envelope | собственный parser + один retry + unreadable/invalid | не доверять модели на границе |
| Timezone/arithmetic | модель придумала 75-минутную сессию | рендер в коде + grounding | арифметику не промптят |
| Checkpointer без DSN | история молча не сохраняется | тест на имена env; `/health/detail` | «healthy» не значит «persistent» |
| Sidecar без volume | история теряется на каждом deploy | задокументировано; нужен RDS | production-ограничение известно |

---

## 2.13 Interview Talking Points

### 90-секундный pitch

> «AI Event Assistant — гостевой ассистент для выставок. Пользователь спрашивает на естественном языке, а система отвечает по live-данным конкретного tenant. Главное решение: мы не даём LLM генерировать SQL. Модель извлекает intent, сущности, фильтры и позиционные ссылки; дальше детерминированный код строит Query Spec, применяет обязательный scope по event и allowed_ids, выполняет parameterized SQL и рендерит значения. Модель только формулирует ответ. Это дало одновременно безопасность доступа, тестируемость и предсказуемость. Вокруг этого — multi-tenant auth, пулы соединений, LangGraph с checkpointing, SSE, AMQP-интеграция с recommender и ECS/CI-CD».

### Три глубоких истории

1. **«Почему не text-to-SQL»**
   - Проблема: права и корректность.
   - Решение: LLM — парсер осей, код — маршрутизатор и SQL builder.
   - Альтернатива: SQL agent с self-correction.
   - Цена: меньше гибкости, больше registry-кода.
   - Проверка: golden SQL, real Postgres, access tests.

2. **«Как мы нашли утечку спикеров»**
   - `Session.speakers` был объявлен без scope, потому что считалось, что у Recommender нет speaker bucket.
   - На самом деле bucket есть; отношение не проверялось.
   - Исправление: scope + relation-level access.
   - Вывод: отсутствие типа в registry — это не разрешение, а дыра.

3. **«Почему брокер не подключался»**
   - Сначала выглядело как security group / сеть.
   - Оказалось: `aio_pika` молча выбрасывает `server_hostname`, TLS проверяет IP против сертификата hostname.
   - Исправление: dial hostname + happy eyeballs.
   - Плюс failure taxonomy, чтобы в следующий раз не идти в EC2 console.

### Что подчёркивать

- AI/ML-архитектура и технический контроль направления.
- Умение строить guardrails вокруг LLM, а не «доверять модели».
- Multi-tenant мышление.
- Production-отладка: TLS, AMQP, ECS, CI.
- Честность про ограничения: sidecar без volume, нет Terraform, нет нагрузки.

### Чего не overclaim

- Не говорить «написал весь сервис в одиночку»: роль — AI/ML-направление, архитектура и интеграция; backend/инфраструктура могли иметь других участников.
- Не говорить «RAG реализован»: это заглушка.
- Не говорить «928 тестов написал»: это собранные cases.
- Не говорить «production-scale»: нет метрик трафика.
- Не говорить «Terraform»: его в AEA нет.

---

## 2.14 Potential Interview Questions

1. **Почему LLM не генерирует SQL?**  
   Права, детерминизм, тестируемость, отсутствие необходимости в self-correction. SQL собирается из registry, все значения — параметры.

2. **Как обеспечивается tenant isolation?**  
   Tenant из origin/body → OAuth lookup в клиентской БД → `db_name`; пулы по `db_name`; SQL scope по `event_id` + `allowed_ids`; relations — через `access.apply`; identity не в checkpoint.

3. **Что происходит, если модель вернула неизвестную сущность?**  
   `IntentInvalid` → clarification, не догадка. Нечитаемый JSON → fallback.

4. **Как работает «второй из предыдущего списка»?**  
   Модель возвращает referent `{source, position}`, код разрешает позицию в `shown_ids`. ID в промпт не попадают.

5. **Почему `route` и `tool` — разные узлы?**  
   Checkpoint на границе: прерывание не теряет routing decision и не переклассифицирует сообщение.

6. **Где хранится состояние диалога?**  
   `AsyncPostgresSaver`; state: messages, last_turn, pending, рабочее множество хода. `entity_ids_dict` — в config, не в state.

7. **Что будет при недоступном Postgres checkpointer?**  
   Граф компилируется без persistence; сервис работает, но контекст не переживает ход. Это задокументированный silent failure; имена env проверяются тестом.

8. **Как устроены пулы?**  
   Lazy, single-flight, LRU, idle TTL, global budget. Ключ — `db_name`, не tenant.

9. **Почему SSE, а не WebSocket?**  
   Односторонний поток токенов; проще через ALB и HTTP; reconnect/replay по `turn_id`. WebSocket не нужен для текущего сценария.

10. **Как гарантируется, что ответ не выдуман?**  
    Значения рендерятся кодом; grounding проверяет literal containment и counts; нарушение логируется. Полной блокировки нет сознательно.

11. **Почему один LLM-вызов на classify и один на format?**  
    Три отдельных format-вызова дали бы три несвязанных абзаца; один classify дешевле и сохраняет контекст. Разделение — задокументированный fallback при недостаточной точности.

12. **Как обрабатываются три intent в одном сообщении?**  
    `MAX_INTENTS=3`, последовательный цикл route→tool; ошибка/вопрос/пусто завершает цепочку; остаток — в `pending`.

13. **Что такое `allowed_ids` и почему для класса 3 только non-zero head?**  
    Это scope доступа из recommender dict. Класс 3 просит систему выбрать, поэтому нулевой score = «разрешено, но не рекомендовано». Классы 2/5 берут весь dict, чтобы не сужать поиск пользователя.

14. **Как AMQP correlates response?**  
    `correlation_id` → future; один consumer; exclusive reply queue; обрыв fail-all'ит ожидания.

15. **Почему TLS был сложным?**  
    `aio_pika` выбрасывает `server_hostname`; pre-resolved IP ломает проверку сертификата. Решение — dial hostname + happy eyeballs.

16. **Что в инфраструктуре?**  
    ECS Fargate, ECR, ALB, CloudWatch, Secrets Manager, VPC/SG, Bitbucket Pipelines. Terraform нет; infra manual/scripts. Checkpointer sidecar без volume.

17. **Был ли production?**  
    Да, по подтверждению пользователя; evidence: `ENVIRONMENT=production`, commit о prod broker logs. Dev подтверждён логом. Топология в репозитории не зафиксирована.

18. **Сколько тестов?**  
    39 файлов, 704 функции, 928 собранных cases по логу. Не пересчитывал в этом проходе.

19. **Что бы вы изменили сейчас?**  
    RDS для checkpointer, Terraform/IaC, semantic positives для benchmark (это про Encoder), нагрузочные тесты, убрать `DEBUG_FRAMES` из production, вынести session registry в shared store при масштабировании.

20. **Где самое слабое место?**  
    Опора на один LLM-вызов classify и эвристики confidence; ограниченный benchmark; отсутствие нагрузки; sidecar persistence.

---

# Решения для Master Project Portfolio

## 0. Согласования Part C

- **DevLink + Remote Access Control Center** — один проект портфолио «DevLink / Remote Access Platform» с двумя реализациями; технические различия сохраняются, код-связь не утверждается.
- **Radio Embedding Factory + Radio Embedding Encoder** — остаются отдельными репозиториями и отдельными карточками; связь описывается как общее ML-направление, не как единая система.
- **ExpoPlatform AI/ML** — один коммерческий опыт (AI Event Assistant, Recommendation Service, RAG Service), но в портфолио это отдельные сервисы с отдельными техническими описаниями.
- **Роль на ExpoPlatform** — пользователь был единственным AI Engineer и отвечал за AI/ML-направление; это фиксируется как зона ответственности, без опоры на git authorship и количество коммитов.
- **Militar** — домен, алгоритмы, архитектура, технологии и инженерные решения описываются открыто; служебные привязки и реальные чувствительные данные не раскрываются.

## 1. AI Event Assistant

- Оставить как **отдельный коммерческий проект** ExpoPlatform, не сливать с Recommendation/RAG в один «продукт».
- Роль: **AI/ML Engineer, ExpoPlatform**, с фокусом на AI/ML-архитектуру, выбор моделей/библиотек, интеграцию и технический контроль.
- Главный акцент: **LLM orchestration с детерминированными guardrails**, multi-tenant backend, SQL safety, AMQP, production deployment.
- Второй акцент: **отладка production** (TLS/AMQP/ECS), а не только «написал код».
- Не использовать количество коммитов и не утверждать единоличное авторство всего backend.

## 2. Embedding-направление

- Оставить **две отдельные карточки**: `Radio Embedding Factory` и `Radio Embedding Encoder`.
- В intro портфолио связать их как **одно ML-направление**, но явно сказать: «два независимых репозитория, не единый pipeline».
- Factory позиционировать как **data/ML platform**: contract, mining, leakage-safe splits, review.
- Encoder позиционировать как **modeling/evaluation**: contrastive fine-tuning, hard negatives, benchmark design.
- `static-moov` оставить отдельным analytics-проектом; не делать его «частью Factory» и не приписывать ему обучение.

## 3. DevLink / Remote Access

- На уровне портфолио — **один проект «DevLink / Remote Access Platform»** с двумя реализациями.
- Внутри сохранять технические различия: DevLink (Node/Express, SSE, Claude Agent SDK/Codex app-server, PIN, Cloudflare Tunnel, Android — planned) и Remote Access (FastAPI, SQLite, JWT/Cloudflare Access, systemd, PWA).
- Не утверждать код-связь между ними: её нет.

## 4. Приоритеты для CV

1. **AI Event Assistant** — для AI/ML и backend-ролей: LLM orchestration, production, multi-tenant.
2. **Radio Embedding Encoder** — для ML-ролей: contrastive learning, evaluation.
3. **Radio Embedding Factory** — для data/ML platform ролей: contract, splits, review.
4. **static-moov** — для data engineering / graph analytics.

## 5. Формулировки, которых избегать

- «Единый embedding pipeline» про Factory + Encoder.
- «Factory обучает модель» / «fine-tuning baseline».
- «928 тестов» как «написал 928 тестов».
- «Spearman 0.219 → 0.439» без пометки obsolete.
- «Production-scale» без трафика.
- «Terraform» в контексте AEA.
- «RAG реализован» в AEA.

---

# Фактические исправления в старых отчётах

| # | Где | Сейчас | Исправить на | Основание |
|---|---|---|---|---|
| 1 | §1 B | «Stage 3 по README ещё не завершён» | README устарел; Stage 3/4 реализованы: classify, routing, SQL, grounding, turn log | код `orchestrator/*`, миграции, коммиты 2026-08-15…09-02 |
| 2 | §1 F | «проверка требует развёрнутой AWS-среды» | dev-деплой подтверждён; production подтверждён пользователем и косвенными evidence | статус-лог, `ENVIRONMENT=production`, commit `5f4c8cb` |
| 3 | §1 A | «Commercial (требует подтверждения)», роль «требует подтверждения» | коммерческий опыт ExpoPlatform; пользователь — единственный AI Engineer направления | подтверждение пользователя + Part C |
| 4 | §1 E | «git содержит 88 коммитов… какие модули ваши» | убрать commit-based оценку; писать про AI/ML-архитектуру, выбор моделей, интеграцию, контроль | правило Part C |
| 5 | §1 D/F | «39 test-файлов» | 39 файлов, 704 функции, 928 собранных cases по логу | `tests/`, статус-лог |
| 6 | §1 C | инфраструктура перечислена без границы | добавить: Terraform в AEA нет; ECS/ALB/ECR настраивались вручную/скриптами | отсутствие `.tf`, `ECS_MANUAL_SETUP.md` |
| 7 | §15 B/C/E | «подготовка датасета, обучение и валидация», «fine-tuning baseline», «обучение в optional-режиме» | только dataset pipeline + review; обучение/benchmark не реализованы; torch/sentence-transformers — заявленные, не используемые | roadmap «не начато», отсутствие train-кода |
| 8 | §15 F | «фактические метрики модели см. в profanity_fuck» | метрики Encoder к Factory не относятся; у Factory метрик нет | разные проекты |
| 9 | §16 F | «Spearman 0.219 → 0.439» | v1 obsolete; v2 `reviewed=false`, `n_pos=0`; semantic-прирост не доказан; E4 v1 0.454 тоже obsolete | `metrics.obsolete.json`, `metrics.json` |
| 10 | §15/§16 B | «Project 1 в связке с Project 2» | Factory связан с `static-moov`; Encoder независим; обмена артефактами нет | код, config, boundary-тесты |
| 11 | §17/§18 | «отдельно от DevLink» | на уровне портфолио — один проект с двумя реализациями; технически независимы | Part C + `PORTFOLIO_FINAL_CHECK.md` |
| 12 | §21 B/G | английский Overview: «fleet operations» | «sales-call processing with a read/acknowledge fleet exception API»; Fleet AI не включён | README ErikFreight, `modules/fleet/router.py` |
| 13 | §19 + сводная таблица | RadarTerra в строке React/TypeScript | vanilla HTML/CSS/JS; убрать из React-строки | `web/index.html`, `app.js`, `styles.css` |
| 14 | Сводная таблица | смешаны OpenAI API, gateway, Ollama | разделить: official OpenAI / OpenAI-compatible gateway (Cloudflare) / Ollama local | конфиги проектов |
| 15 | §22 | F0.5=1.0 приписан semantic matcher | semantic опционален; вклад не подтверждён; решающий вклад — fuzzy + context rules | артефакты метрик |
| 16 | §1/§2/§3/§6/§7 E | commit-based формулировки | заменить на подтверждённое владение AI/ML-направлением; для backend/инфры — отдельно | Part C |

---

# Темы для освежения перед интервью

## LLM / orchestration

- LangGraph: `StateGraph`, conditional edges, checkpointing, `AsyncPostgresSaver`, thread_id, state schema.
- Разница между «LLM выбирает tool» и «LLM извлекает оси, код маршрутизирует».
- Structured output / JSON mode, retries, unreadable vs invalid.
- Grounding и почему literal containment работает только когда значения отрендерены кодом.
- Prompt injection: почему SQL и доступ не доверяют модели.

## Backend / async

- FastAPI lifespan, dependency injection, StreamingResponse/SSE.
- `asyncio` locks, single-flight, LRU, connection budget.
- Идемпотентность, replay, сериализация ходов.
- Graceful degradation и failure taxonomy.

## SQL / data safety

- Parameterized queries, identifiers vs values, reserved words, mixed-case columns.
- Row scoping: mandatory predicates, `allowed_ids`, relation-level access.
- `run_query` vs `run_count` vs `run_distribution`.
- Golden queries и тестирование против реальной схемы.

## Messaging

- AMQP RPC pattern: `reply_to`, `correlation_id`, exclusive queue, prefetch.
- TLS: hostname verification, SNI, happy eyeballs, почему pre-resolve в IP ломает сертификат.
- Amazon MQ vs self-hosted RabbitMQ.

## AWS / CI-CD

- ECS Fargate task definition vs service, ALB target groups, health checks.
- ECR image tagging, task definition revisions, force-new-deployment.
- Secrets Manager и task role.
- CloudWatch logs и startup diagnostics.
- Честно: Terraform не использовался.

## ML / evaluation

- Contrastive learning: MNRL, in-batch negatives, triplets, batch size.
- Hard-negative mining и почему он может ухудшить margin.
- Leakage: group-aware split, temporal holdout, near-duplicate warnings.
- Metric validity: Spearman на смешанных задачах, duplicate robustness, semantic positives.
- Почему «0.219 → 0.439» — плохой слайд без контекста.

---

# Оставшиеся неопределённости

1. **Второй ноутбук не проверен.** `/media/nik` пуст; выводы по Militar сделаны только по `/home/nik/work`. Если на втором ноутбуке есть другая версия корпуса или отчётов, выводы могут требовать уточнения.
2. **Точная production-топология AEA не зафиксирована в репозитории.** Имена cluster/service, дата production-деплоя и факт HTTPS скрыты в переменных окружения/инфраструктуре. Evidence косвенные.
3. **928 тестов.** 39 файлов и 704 функции подтверждены grep'ом по исходникам; 53 parametrize — подтверждены. 928 — явно указано в `doc/EP-42404_STATUS.md` («928 тестов») для сборки `274e230`; это число собранных тестовых случаев с учётом параметризации, а не тестовых функций. `pytest --collect-only` в этом проходе не запускался.
4. **Factory review API, похоже, не использовался.** Gold Set = 0, review log отсутствует. Это вывод по артефактам, а не по намерению.
5. **Полное происхождение `sl.xlsx` и его роль** не проверялись глубже; это собственный доменный словарь, не корпус.
6. **Encoder без git; путь в benchmark-артефактах указывает на другую машину.** `metrics.json._meta.model` содержит путь `/home/nik/work/my/миллитар/...`, тогда как текущий каталог — `/home/nik/work/my/militar/...`; директория `миллитар` на этой машине не существует. Это подтверждает, что Encoder и его benchmark запускались на другом окружении. Датировка и авторство по файлам недоказуемы.
7. **Пересечение корпусов Factory и Encoder не измерено побайтово.** Известно: 7 источников в canonical против 5 у Encoder, разные парсинг/нормализация. Доля фактического пересечения не подсчитана (и не должна раскрываться в деталях).
8. **E4: сколько именно hard negatives попало в 1 500 training examples** — конфиг `use_hard_negatives=true`, но точная пропорция не проверялась. Это влияет на интерпретацию E4.
9. **Нет подтверждённых продуктовых метрик AEA:** число тенантов, events, запросов, latency, конверсия. В отчёте их быть не должно.
10. **Stage 4 manual testing scope** известен по статус-логу, но полный чек-лист и результаты прогонов не восстановлены.

---

**Итог:** оба направления можно уверенно защищать на интервью, если разделять три вещи: что реализовано, что измерено и что только заявлено. Сильнейшие истории — детерминированные guardrails вокруг LLM в AEA и методологическая честность embedding-benchmark. Слабые места — отсутствие semantic positives у Encoder, незавершённое обучение у Factory, production-инфраструктура AEA без IaC и с эфемерным checkpointer.
