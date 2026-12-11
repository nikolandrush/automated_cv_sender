# Техническое задание: Job Search & Application Assistant

## 1. Цель проекта

Разработать персональную систему управления поиском работы, вакансиями, резюме и историей откликов.

Рабочее название: `Job Search Assistant`.

## Текущий статус реализации

| Этап | Статус |
|---|---|
| Stage 0 — Repository discovery | Завершён |
| Stage 1 — Candidate Profile + CV drafts | Завершён |
| Stage 2 — Backend foundation | Реализация завершена; runtime проверен в Docker/PostgreSQL |
| Stage 3 — Vacancy identity and application workflow | Реализован; runtime проверен на рабочей БД |
| Stage 4 — Resume management foundation | Реализован; CV, matching review и cover-letter workflow подключены |
| Interview/calendar scheduling foundation | Реализованы provider contract и правила планирования; Google Calendar connector не подключён |
| Stage 5 — Verification | Djinni-канал проверен end-to-end; полный pytest/regression run выполнен; остаётся подключение следующего источника |

| Компонент | Статус |
|---|---|
| JSON ingestion и SourceAdapter contract | Готово |
| Exact / fuzzy matching | Готово |
| Ручное подтверждение fuzzy-кандидатов | Готово |
| Дедупликация по external ID и normalized URL | Готово |
| Защита от конфликтов Company/Role при source identity | Готово |
| Application duplicate protection и явное создание отдельного Application | Готово |
| ResumeProvider interface | Готово |
| DraftResumeProvider | Готово; не добавляет неподтверждённые факты |
| Resume generation endpoint | Готово: `POST /api/resume-profiles/{profile_id}/generate` |
| Generation-to-Vacancy linkage | Готово |
| Basic gap analysis | Готово |
| Resume version numbering | Готово |
| Resume models, API and migration `0004` | Готово |
| Five base ResumeProfile records | Seed script готов; загрузка в PostgreSQL test DB ожидает доступную БД |
| Vacancy-specific CV adaptation | Реализовано через evidence-based provider |
| Extended evidence-based gap analysis | Реализовано: matches, gaps, required terms, unsupported-claims guard |
| Resume workflow tests | Добавлены; runtime API-проверка ожидает PostgreSQL |
| Реальная проверка Alembic migration | PostgreSQL runtime-проверка ожидает доступную test DB |
| Обработка конкурентного импорта | Savepoint/retry и DB identity constraints реализованы; PostgreSQL runtime-проверка не выполнена |

### Аудит автономного цикла (2026-12-02)

| Компонент | Текущее состояние | Недостающая функциональность / следующий шаг |
|---|---|---|
| Background Scheduler | Реализован опциональный asyncio scheduler; в текущем Docker runtime включён с интервалом 10 минут | После исправления live-form завершить проверку автоматической подачи |
| Agent Orchestrator | Реализован persisted `AgentRun`, ручной запуск `POST /api/agent/run`, RSS ingestion, scoring и подготовка Application с evidence-based CV и коротким cover letter | Проверить связку с Djinni submit stage на следующей `ready_for_submission` заявке |
| Vacancy scoring | Реализован evidence-based score endpoint `GET /api/vacancies/{id}/score` с RoleProfile, confirmed facts и CV terms | Настроить пользовательские веса/порог после runtime-валидации |
| Search profiles | Реализованы сохраняемые профили поиска с include/exclude keywords, локацией, форматом работы, min score и привязкой к CV | Настроить пользовательские веса и дополнительные query-параметры Djinni после накопления истории |
| Persistent State | Реализованы миграция `0006`, `AgentRun`, `Notification` | Добавить состояния ответа рекрутера и resume последнего шага workflow |
| Action Policy | Реализована защита от повторной подачи, отсутствующего канала и неподключённого submit adapter | Подключить проверенный adapter конкретной площадки |
| Notification Queue | Реализована PostgreSQL-очередь и API pending/acknowledge | Добавить пользовательский delivery channel |
| Source Adapters | Реализованы ручной JSON adapter, DOU RSS adapter и Djinni RSS adapter; DOU polling включён после явного согласия пользователя (`DOU_AUTOMATION_CONSENT=true`) | Djinni и DOU читаются каждые 10 минут; для остальных площадок нужен подтверждённый machine-readable канал |
| Application submission | Djinni Playwright submit stage подключён к scheduler и `POST /api/agent/run`; отправляются только `ready_for_submission` и только при `AUTONOMOUS_AUTO_SUBMIT=true`. Неподходящие вакансии и уже поданные заявки переводятся в `needs_attention` и больше не повторяются | End-to-end проверено: Application #3 отправлена автоматически с Djinni confirmation `?applied=ok`, повторный цикл не создал дублей |
| Submission confirmation | Реализован переход через `POST /api/applications/{id}/confirm-submission`; без external reference `submitted` запрещён | Подключить подтверждение из допустимого DOU workflow |
| Communication tracking | Модели Application/Interview и статусы готовы | Подключить безопасный источник входящих ответов |
| Google Calendar | Есть `CalendarProvider` contract и planner rules | OAuth credentials и реальный Google Calendar provider не подключены |

### Исследование следующей площадки (2026-12-02)

| Площадка | Получение вакансий | Авторизация и автоматизация | Подача и статусы | Оценка |
|---|---|---|---|---|
| Djinni | Публичная страница поиска и RSS `https://djinni.co/jobs/rss/` подтверждены live-проверкой 2026-12-02; RSS отдаёт title, URL, description, pubDate и numeric job ID | Требуется пользовательский аккаунт для отклика; автоматизированный доступ к account workflow требует отдельного разрешения площадки | Подача через account UI; публичный submit/status API не подтверждён | Высокая продуктовая ценность, средняя техническая реализуемость: RSS discovery уже подключён, автономный submit только после разрешённого authenticated adapter |
| LinkedIn | Официальные API требуют регистрации приложения и доступов; job APIs являются vetted/approved programs | User Agreement запрещает crawlers/scripts/robots для scraping и обход access controls | Apply/Apply Connect существует, но доступ к Apply Connect — партнёрская/approved интеграция; обычный personal workflow нельзя автоматизировать скрытыми запросами | Низкая для single-user agent без approved partner access |
| Work.ua | Публичный пользовательский интерфейс; подтверждённого публичного job-search API/RSS для candidate workflow не найдено | Account нужен не всегда для просмотра, но нужен для features и отслеживания откликов; автоматизация submit не подтверждена | UI хранит факт отклика и позволяет следить за статусом вакансии; submit через UI | Средняя для handoff, низкая для автономной подачи |
| robota.ua | Публичные vacancy pages; подтверждённого публичного candidate API/RSS не найдено | Требуется account для отклика; автоматизация через UI/API не подтверждена | Отклик и коммуникация через пользовательский workflow; публичный submit/status API не найден | Низкая/средняя для discovery, низкая для автономного submit |

**Приоритет:** по продуктовой ценности первым источником выбирается Djinni. RSS discovery уже подтверждён и подключён. Следующий этап — PostgreSQL ingestion validation, затем authenticated Djinni workflow: локальная Ollama-модель формирует ответы только из подтверждённых фактов, а отдельный adapter выполняет подачу только при наличии разрешённой сессии, пользовательского согласия и внешнего подтверждения результата. Work.ua, DOU и robota.ua остаются следующими источниками примерно одного приоритета. LinkedIn остаётся отдельным низкоприоритетным вариантом без approved partner access.

**Проверки автономного ядра:** DOU polling не выполняется при `DOU_AUTOMATION_CONSENT=false`; scheduler создаётся только при `AUTONOMOUS_AGENT_ENABLED=true` и использует `AUTONOMOUS_POLL_INTERVAL_MINUTES`; PostgreSQL advisory lock не допускает параллельный цикл, а следующий цикл помечает оставшийся `running` AgentRun как interrupted/failed. Runtime-проверка этих условий требует доступной PostgreSQL test DB.

### Work.ua Discovery + User Handoff (исследование 2026-12-02)

Официальные материалы Work.ua подтверждают пользовательские рассылки по сохранённым поискам через email, Telegram, Viber, уведомления сайта и push, но не дают публичного candidate RSS/API с полями вакансии, предназначенного для внешнего job-search agent. Найденные API/CRM-интеграции относятся к employer-side СУН и импорту кандидатов, а не к поиску и отклику соискателя. Условия Work.ua регулируют использование сервиса и обработку персональных данных; автоматический Apply через UI не подключается.

Результат: Work.ua SourceAdapter не реализован, поскольку допустимый machine-readable discovery endpoint не подтверждён. Разрешённый следующий вариант — адаптер входящих уведомлений пользователя (email/Telegram) после отдельного подключения соответствующего канала и согласия пользователя. Такой адаптер должен извлекать прямую ссылку на вакансию, после чего существующие ingestion, deduplication, scoring, CV adaptation, `ready_for_submission`, notification queue и `confirm-submission` могут использоваться без изменения архитектуры.

Live-ограничение: в текущем sandbox нет доступа к пользовательской почте/Telegram, Work.ua account или внешнему runtime; live feed/API validation не выполнялась.

### Повторный аудит источников (2026-12-04)

- **Djinni**: RSS-лента работает; 592 постинга / 514 вакансий, все `external_job_id` уникальны. Дубликаты заявок на одну вакансию отсутствуют; 4 подтверждённые отправки (#2, #3, #6, #11) отвечают HTTP 200 по сохранённым URL.
- **DOU**: RSS-лента работает после согласия пользователя; 211 постингов / 210 вакансий, дубликатов нет. Две подходящие заявки (#4, #10) остаются `ready_for_submission`, потому что публичного submit-адаптера у DOU нет.
- **Work.ua**: `https://www.work.ua/jobs-rss/` и поисковые варианты возвращают HTTP 403 с заголовком `cf-mitigated: challenge` (Cloudflare). Публичный machine-readable feed с хоста приложения недоступен; scraping UI/API не реализован.
- **robota.ua**: `rss`, `rss/all`, `api/vacancies` и `robots.txt` возвращают Cloudflare challenge (HTTP 403). Подтверждённого machine-readable endpoint нет; scraping не реализован.
- **LinkedIn**: `robots.txt` и User Agreement прямо запрещают automated access/crawlers без письменного разрешения; approved partner API у пользователя нет. Адаптер не реализован.
- **Вывод**: кроме Djinni и DOU, безопасно подключаемых источников сейчас нет. Следующий допустимый путь для Work.ua/robota.ua/LinkedIn — adapter входящих уведомлений (email/Telegram) с извлечением прямой ссылки; он требует пользовательских credentials и будет подключаться вместе с Telegram.

Система должна обеспечивать:

1. Учёт вакансий из нескольких источников.
2. Дедупликацию вакансий по компании и названию роли.
3. Хранение всех публикаций одной вакансии с разных платформ.
4. Управление историей откликов и повторными обращениями.
5. Формирование специализированных резюме из существующих документов пользователя.
6. Адаптацию резюме под конкретную вакансию.
7. Подготовку к последующей автоматизации сбора вакансий и отправки заявок.

Это персональная система одного пользователя. Не нужно строить SaaS или multi-tenant архитектуру.

## 2. Ограничения первой версии

Первая версия должна быть рабочим MVP с полноценной архитектурной основой.

В текущем этапе:

- реализовать backend и REST API;
- подготовить PostgreSQL-модели и миграции;
- реализовать управление вакансиями, публикациями и откликами;
- реализовать базовую логику дедупликации;
- реализовать основу управления резюме;
- сформировать первые специализированные резюме из существующей базы документов;
- обеспечить просмотр API через Swagger.

Не входит в текущий объём:

- автоматический scraping всех job-платформ;
- обход CAPTCHA и защит сайтов;
- автоматическая отправка на площадках без разрешённого authenticated adapter;
- сложная ML/embedding-based дедупликация;
- отдельный frontend сверх текущего web-интерфейса.

Для Djinni authenticated Playwright adapter уже подключён как отдельный разрешённый канал. Его массовый runtime ещё не считается принятым до успешной проверки следующей одной заявки и повторного цикла без дублирования.

Архитектура должна предусматривать последующее подключение этих возможностей через отдельные adapters (адаптеры).

## 3. Технологический стек

Предлагаемая основа:

- Python 3.12+
- FastAPI
- PostgreSQL
- SQLAlchemy 2.x
- Alembic
- Pydantic v2
- httpx
- pytest
- Docker Compose

Использовать асинхронную архитектуру там, где это действительно оправдано.

Не использовать Qdrant и pgvector на текущем этапе. PostgreSQL остаётся единственной поддерживаемой СУБД и источником истины. Для дедупликации вакансий по-прежнему достаточно нормализации строк и простого fuzzy matching.

### 3.1 Semantic matching и VectorStore

Semantic Vacancy-to-CV Matching Engine должен использовать локальные embeddings через Ollama. На текущем этапе временной рабочей моделью является `mxbai-embed-large`; имя модели, версия и размерность задаются конфигурацией, а не зашиваются в код. Embeddings и их метаданные хранятся средствами PostgreSQL; отдельная vector database не вводится. При текущем небольшом объёме данных cosine similarity вычисляется в Python.

Архитектура должна содержать абстракцию `VectorStore`, которая определяет операции сохранения, получения и инвалидирования embeddings. Первоначальная реализация использует PostgreSQL как storage и Python как similarity layer. В будущем `VectorStore` может быть заменён реализацией на pgvector или Qdrant без переработки Matching Engine, но подключение этих технологий сейчас не является частью MVP.

Embedding cache обязан сохранять как минимум: тип фрагмента, источник, идентификатор сущности, хеш исходного текста, имя и версию embedding-модели, размерность, timestamp и embedding payload. Для текущей конфигурации фиксируется `mxbai-embed-large` с размерностью `1024` как временная рабочая точка benchmark. Изменение исходного текста, модели, версии или размерности должно приводить к cache miss/invalidation; embeddings разных моделей/версий/размерностей нельзя смешивать.

LLM-интеграцию проектировать через отдельный provider interface. Для текущего single-user приложения допускается только локальный provider (Ollama/совместимый loopback runtime), выключенный по умолчанию. Внешние LLM/API не используются. Детерминированный evidence-based scoring остаётся источником истины; локальная модель может формулировать объяснения и простые ответы только из подтверждённых Candidate Facts.

## 4. Основная архитектура данных

Критически важно разделить три сущности.

### 4.1 Company

Единая запись компании.

Поля:

- id
- name
- normalized_name
- aliases
- website
- created_at
- updated_at

Aliases позволяют связывать альтернативные написания одного работодателя.

### 4.2 Vacancy

Каноническая вакансия — одна реальная позиция в компании.

Поля:

- id
- company_id
- role_title
- normalized_role_title
- description
- description_summary
- seniority
- salary_min
- salary_max
- currency
- location
- work_format
- english_level
- requirements
- responsibilities
- status
- first_seen_at
- created_at
- updated_at

Один Vacancy ID должен объединять все обнаруженные публикации этой вакансии.

### 4.3 VacancyPosting

Отдельная публикация вакансии на конкретной платформе.

Поля:

- id
- vacancy_id
- platform
- external_job_id
- posting_url
- application_url
- original_source_url
- raw_title
- raw_company_name
- raw_description
- posted_at
- first_seen_at
- last_seen_at
- description_hash
- posting_status
- created_at

Для одной Vacancy может существовать несколько VacancyPosting.

Пример:

VAC-001:

- Djinni posting;
- DOU posting;
- LinkedIn posting;
- corporate career page posting.

Все они принадлежат одной канонической вакансии.

Важно различать:
- платформу первого обнаружения;
- настоящий первоисточник, если он известен;
- платформу фактической подачи заявки;
- адрес фактической отправки.

Не считать первую обнаруженную публикацию автоматически первоисточником.

## 5. Дедупликация вакансий

Это намеренно простая бизнес-логика.

Основное правило:

`Vacancy identity = normalized_company + normalized_role_title`

Компания и название роли являются главными признаками идентичности.

### 5.1 Нормализация компании

Реализовать:

- lowercase;
- trim;
- нормализацию пробелов;
- удаление незначимых символов;
- нормализацию распространённых юридических приставок и суффиксов;
- поддержку aliases.

Не объединять разные компании только из-за частичного совпадения названий.

### 5.2 Нормализация роли

Реализовать:

- lowercase;
- удаление лишних пробелов;
- нормализацию пунктуации;
- обработку очевидных различий написания;
- простое fuzzy matching для небольших расхождений.

Например:

`Senior AI/ML Engineer`

`Senior AI ML Engineer`

`Senior AI & ML Engineer`

должны распознаваться как очень похожие названия.

### 5.3 Правила объединения

1. Полное совпадение нормализованной компании и роли — автоматическое связывание публикации с существующей вакансией.
2. Совпадение компании и высокая похожесть роли — кандидат на автоматическое связывание согласно настраиваемому threshold.
3. Неоднозначные совпадения — ручная проверка.
4. Платформа не участвует в идентификаторе Vacancy.
5. Пользователь должен иметь возможность вручную объединить две вакансии.
6. Пользователь должен иметь возможность разделить ошибочно объединённую вакансию на две.

Не разрабатывать сложный универсальный entity resolution engine. Нужна прозрачная, объяснимая логика.

Предусмотреть ручной просмотр кандидатов на объединение.

## 6. История откликов

Сущность Application.

Один Vacancy может иметь несколько Application records.

Поля:

- id
- vacancy_id
- posting_id
- submission_platform
- submission_url
- resume_document_id
- status
- submitted_at
- last_status_change_at
- recruiter_name
- recruiter_contact
- response_received_at
- notes
- submission_evidence
- created_at
- updated_at

Возможные статусы:

- draft
- ready_for_submission
- submitted
- acknowledged
- recruiter_contact
- interview
- rejected
- withdrawn
- no_response
- closed

Фактический статус отправки не должен устанавливаться только нажатием кнопки. Необходимо сохранять подтверждение отправки или вручную отмеченный пользователем факт.

### 6.1 Повторная отправка

Повторный отклик через другую платформу разрешён, но только после явной команды пользователя.

Пример:

1. Отправлено через Djinni.
2. Прошло 1–3 дня.
3. Ответа нет.
4. Пользователь выбирает LinkedIn.
5. Создаётся новая Application record для той же Vacancy.
6. История первого отклика сохраняется.

Не создавать новую Vacancy при повторном отклике.

### 6.2 Защита от дублирования

Повторная заявка тому же работодателю через другого рекрутера или агентство требует ручного подтверждения.

Система должна показать предупреждение, если уже есть активная заявка на эту вакансию.

Никаких автоматических повторных отправок по таймеру.

### 6.3 Напоминания

Предусмотреть поле настройки интервала ожидания ответа.

Стандартное значение — 48 часов, пользователь может изменить его.

В первой версии достаточно вычислять, какие заявки требуют внимания. Сами повторные заявки не отправлять.

## 7. Генерация специализированных резюме

Это одна из ключевых функций проекта.

Система должна использовать уже существующие документы пользователя как базу профессионального опыта.

### 7.1 Источники

В первую очередь искать:

- `AI_ENGINEERING_INTERVIEW_KNOWLEDGE_BASE_v3.md`
- `AI_ENGINEERING_INTERVIEW_KNOWLEDGE_BASE_v2.md`
- `AI_ENGINEERING_INTERVIEW_KNOWLEDGE_BASE_v1.md`
- `MASTER_PROJECT_PORTFOLIO.md`
- `PROJECT_PORTFOLIO_REPORT_HP.md`
- `PROJECT_PORTFOLIO_REPORT_HP_v2.md`
- другие существующие technical reviews, audits и portfolio documents.

Проверить фактическое наличие файлов и доступность содержимого. Не считать файл прочитанным только потому, что он указан в этом списке.

Важно:

- v3 содержит HP-only материал;
- v1 и Master Portfolio содержат также историческую информацию о Dell-проектах;
- Dell-only проекты можно использовать при подготовке CV, если они подтверждаются имеющимися источниками;
- уровень доказательности Dell-материалов должен сохраняться;
- не выдавать DOC VERIFIED за CODE VERIFIED.

Исходные документы не изменять.

### 7.2 Сначала сформировать Candidate Profile

Не генерировать CV сразу из несвязанных фрагментов документов.

Сначала создать структурированную базу фактов:

- Professional Summary;
- technical skills;
- engineering experience;
- project experience;
- responsibilities and ownership;
- architecture and technical decisions;
- measurable achievements;
- deployment experience;
- self-hosted LLM experience;
- education;
- English level;
- other relevant information.

Для каждого факта по возможности сохранять:

- source_document;
- source_section;
- evidence_status;
- project;
- confidence.

Не придумывать образование, должности, компании, даты, метрики и достижения.

Не подменять отсутствие информации предположениями.

Candidate Profile должен сохранять не только проектные факты, но и CV-critical fields: canonical name, contact details, employment chronology, companies, roles, dates, education, languages, technology evidence periods и source/evidence status. Если поле отсутствует в исходных документах, оно должно быть явно помечено как `TO_BE_CONFIRMED` и не может быть заполнено генератором догадкой.

### 7.3 Первоначальные варианты резюме

Подготовить пять базовых специализированных CV:

1. `CV_AI_Engineer`
   - Applied AI Engineer
   - AI Engineer
   - Generative AI Engineer

2. `CV_Agentic_AI_Engineer`
   - Agentic AI Engineer
   - AI Agent Engineer
   - LLM Engineer
   - AI Integration Engineer

3. `CV_ML_Engineer`
   - Machine Learning Engineer
   - Applied ML Engineer
   - AI/ML Engineer
   - Recommendation Systems Engineer

4. `CV_RAG_AI_Data_Engineer`
   - RAG Engineer
   - AI Search Engineer
   - AI Data Engineer
   - Vector Search Engineer

5. `CV_AI_Platform_Inference`
   - AI Platform Engineer
   - ML Platform Engineer
   - AI Inference Engineer
   - LLM Infrastructure Engineer

Резюме должны быть краткими, профессиональными, на английском языке и ориентированными на международный IT-рынок.

Каждое базовое CV является самостоятельным документом, а специализация меняет позиционирование, порядок и глубину раскрытия опыта, но не его полноту. Минимальные обязательные разделы каждого CV: `Contact Information`, `Professional Summary`, `Technical Skills`, `Professional Experience`, `Education`, `Selected Projects` и `Languages` при наличии языковых фактов.

Technical Skills должны по возможности указывать подтверждённый период/проект использования и evidence status. Professional Experience должна сохранять хронологию, компанию, роль и даты; при конфликте дат публиковать безопасную пометку `TO_BE_CONFIRMED`, а не выбирать дату молча. Selected Projects должны описывать задачу, личную ответственность, конкретные инженерные действия и подтверждённый результат, а не только краткое название проекта.

Ориентир — 1–2 страницы, если объём релевантного опыта это позволяет; этот ориентир не разрешает удалять обязательные разделы, хронологию или релевантный подтверждённый опыт.

Не нужно перечислять все проекты. В каждом CV должны оставаться наиболее релевантные проекты и инженерные достижения.

### 7.4 Адаптация под конкретную вакансию

В дальнейшем система должна уметь:

1. Получить описание вакансии.
2. Определить целевые требования.
3. Выбрать наиболее подходящий базовый CV.
4. Извлечь релевантные факты из Candidate Profile.
5. Перестроить Professional Summary.
6. Переставить проекты и технологии по релевантности.
7. Адаптировать bullet points.
8. Сформировать список совпадений и пробелов.
9. Сгенерировать новую версию CV.

Нельзя добавлять навыки только потому, что они указаны в вакансии.

Если вакансия требует C++, PyTorch production, Spark, Kubernetes или другую технологию, которая не подтверждена в Candidate Profile, это должно быть видно в gap analysis.

Каждая версия резюме должна сохранять связь с исходной вакансией и использованными фактами.

Адаптация не может превращать полноценное базовое CV в краткий project summary: обязательные разделы, контактный блок, образование, хронология опыта и evidence-периоды технологий сохраняются. `TO_BE_CONFIRMED` поля могут быть показаны пользователю как незаполненные, но не должны маскироваться под подтверждённые данные.

### 7.4.1 Semantic Vacancy-to-CV Matching Engine

Перед ранжированием система структурированно извлекает из вакансии требования, обязанности, технологии, уровень, формат работы, локацию, обязательные условия и признаки контекста. Извлечение не должно превращать неподтверждённые предположения в Candidate Facts.

Вакансия, каждый из пяти CV, проекты и CandidateFacts разбиваются на контекстные chunks. Каждый chunk сохраняет тип секции (`requirements`, `responsibilities`, `summary`, `experience`, `project`, `technology`, `candidate_fact` и т.п.), источник документа/факта, исходный текст и связь с родительской сущностью. Chunking должен сохранять границы и контекст секций, а не только плоский список строк.

Для каждой вакансии выполняется отдельное semantic matching с каждым из пяти CV. Результатом является объяснимый ranking всех пяти CV, а не выбор по совпадению названия роли. Для каждого CV сохраняются semantic similarity, технические совпадения, покрытие обязательных требований, совместимые RoleProfile, использованные CandidateFacts, пробелы и причины отклонения.

Итоговый Hybrid Scoring объединяет:

1. semantic similarity между контекстными chunks вакансии и CV;
2. технические и терминологические совпадения;
3. evidence coverage по подтверждённым CandidateFacts;
4. совместимость с RoleProfile;
5. hard constraints вакансии.

Hard constraints проверяются отдельно до финального решения. Высокое semantic similarity не может компенсировать невыполнение обязательного требования, запретной локации, формата или другого явно заданного ограничения. `RoleProfile.associated_resume_profile_id` используется как явная связь кандидата на CV и имеет приоритет над эвристическим совпадением заголовков.

Fallback на первый активный CV запрещён. Если ни один CV не достигает минимальной уверенности, нарушает hard constraint, не может быть связан с RoleProfile или необходимые embeddings/локальная Ollama недоступны, система возвращает безопасный статус `NEEDS_USER_INPUT`, создаёт объяснение причины и не подготавливает автоматическую подачу.

Адаптация CV выполняется только на основе подтверждённых фактов и выбранного ranking. Нельзя добавлять навык, опыт, метрику, работодателя, образование или другой claim только потому, что он присутствует в вакансии. Каждая адаптированная версия сохраняет ссылки на vacancy, выбранный CV, chunks, CandidateFacts, модель embeddings и gap analysis.

Критерии приёмки Semantic Matching Engine:

- все пять CV ранжируются для каждой проверяемой вакансии;
- ranking содержит числовые компоненты Hybrid Scoring и текстовое объяснение;
- в объяснении видны подтверждающие chunks, источники и CandidateFacts;
- hard constraints блокируют результат независимо от semantic score;
- `associated_resume_profile_id` влияет на выбор в соответствии с RoleProfile;
- отсутствие уверенного совпадения не приводит к выбору первого CV и возвращает `NEEDS_USER_INPUT`;
- изменение текста, embedding-модели или её версии приводит к cache miss/invalidation;
- при остановленной или недоступной Ollama система не выдумывает embeddings, claims или ranking;
- адаптированный CV не содержит неподтверждённых утверждений;
- текущая реализация работает на PostgreSQL + Python cosine similarity без Qdrant и pgvector.
- рабочая модель задаётся конфигурацией и по умолчанию равна `mxbai-embed-large`; её имя, версия и размерность сохраняются вместе с каждым embedding;
- после накопления большего числа вакансий и подтверждённых вручную соответствий benchmark повторяется, а смена модели запускает отдельную версию cache и не смешивает старые embeddings с новыми.

Последовательность реализации:

1. Зафиксировать схемы структурированных требований, типов chunks, источников и cache metadata.
2. Реализовать локальный Ollama embedding provider с проверкой loopback endpoint и модельной версии.
3. Реализовать PostgreSQL-backed `VectorStore` и хеширование/инвалидацию cache.
4. Реализовать contextual chunking вакансий, CV, проектов и CandidateFacts.
5. Реализовать Python cosine similarity и matching каждой вакансии с каждым из пяти CV.
6. Добавить hard constraints, RoleProfile compatibility и Hybrid Scoring.
7. Реализовать объяснимый ranking и `NEEDS_USER_INPUT`; удалить любые first-CV fallbacks.
8. Подключить ranking к evidence-based CV adaptation и сохранению gap analysis.
9. Добавить unit-, integration- и failure-тесты для cache, недоступной Ollama, hard constraints, ranking и отсутствия неподтверждённых claims.

### 7.4.2 Текущий runtime matching и submission workflow

Текущий runtime использует PostgreSQL как единственную БД и локальную Ollama для embeddings. Векторное хранилище не выносится в Qdrant или pgvector: embeddings и метаданные сохраняются в PostgreSQL, а cosine similarity вычисляется в Python. Абстракция `VectorStore` сохранена для будущего подключения другой реализации.

В Docker Compose зафиксированы следующие рабочие параметры:

- `EMBEDDING_MODEL=mxbai-embed-large`;
- `EMBEDDING_MODEL_VERSION=latest`;
- `EMBEDDING_DIMENSION=1024`;
- `LOCAL_LLM_BASE_URL=http://host.docker.internal:11434`;
- `AUTONOMOUS_AGENT_ENABLED=true`;
- `AUTONOMOUS_POLL_INTERVAL_MINUTES=10`;
- `AUTONOMOUS_AUTO_SUBMIT=true`;
- `DJINNI_BROWSER_ENABLED=true`;
- отдельный persistent Playwright profile: `/app/.runtime/djinni-playwright-profile`.

Ollama не должна использовать профиль или cookies основного Chrome. Первая авторизация выполняется вручную через `scripts/djinni_browser_login.py`; последующие запуски используют только отдельный persistent profile. CAPTCHA, MFA, login redirect и изменившаяся форма являются безопасными стоп-условиями.

Жизненный цикл автоматической подачи:

1. `AgentOrchestrator.run_once()` получает и дедуплицирует вакансии, выполняет matching/ranking и создаёт `Application` со статусом `ready_for_submission` только при разрешённом решении.
2. Оркестратор сохраняет краткий cover letter, составленный только из подтверждённых фактов и релевантных проектов; язык определяется по тексту вакансии, для англоязычных вакансий используется английский.
3. Scheduler и `POST /api/agent/run` вызывают `submit_ready_applications()` только при включённых `AUTONOMOUS_AUTO_SUBMIT` и `DJINNI_BROWSER_ENABLED`.
4. Для каждой заявки выбирается CV по сохранённому `resume_version_id` и маппингу профиля на загруженный Djinni PDF. Fallback на первый CV не допускается.
5. Adapter открывает вакансию в отдельном Playwright profile, раскрывает форму, заполняет сообщение и выбирает соответствующий CV. Статус `submitted` и внешний URL записываются только после проверяемого подтверждения Djinni (`applied=ok` или явный confirmation marker).
6. При ошибке формы, CAPTCHA/MFA, отсутствии авторизации или недоступном компоненте заявка не отправляется; в `ApplicationStatusHistory` сохраняется причина, а цикл останавливается на этой заявке. Если Djinni сообщает, что профиль не соответствует требованиям, или заявка уже была подана, Application переводится в `needs_attention` и повторно не выбирается.

Текущий факт runtime-проверки на 2026-12-03:

- Docker image собран с Playwright Chromium и системными зависимостями;
- Alembic migration `0011_application_cover_letter` применена;
- контейнер app работает на `8000`, PostgreSQL и Jaeger запущены;
- для локальных embeddings добавлен compose-сервис `ollama-bridge`: контейнер `app` не мог достучаться до Ollama на хосте из-за сетевого фильтра bridge-proxy, поэтому app подключён к разрешённой подсети `172.31.250.0/24`, а bridge проксирует запросы к локальной Ollama. Проверено: `OllamaEmbeddingProvider().embed([...])` возвращает вектор размерности 1024;
- Application #1 (`Forward Deployed Engineer`) переведена в `needs_attention`. Live-DOM показал, что форма отклика не рендерится вообще: контейнер `#apply_job` пуст, а Djinni прямо сообщает «Ваш профіль не відповідає деяким вимогам» (локация: страны ЕС, тогда как в профиле Украина; зарплатные ожидания ниже указанных). Это ограничение площадки, поэтому принудительная отправка не выполнялась и повторные попытки прекращены;
- Application #2 (`Senior AI Platform Engineer`) — `submitted`, Djinni reference `?applied=ok`;
- Application #3 (`AI Engineer / AI Product Engineer`) — `submitted` **новым автоматическим циклом** через `submit_ready_applications`, Djinni reference `https://djinni.co/jobs/860975-ai-engineer-ai-product-engineer/?applied=ok`. Это первая подтверждённая end-to-end автоматическая подача: подготовка заявки, выбор CV, Playwright submit и запись внешнего confirmation;
- повторный ручной `POST /api/agent/run` после подачи вернул `applications_prepared=0`, `submission.attempted=0`, `submitted=0`; повторной отправки уже `submitted` заявок нет;
- полный rebuild вакансий выполнен скриптом `scripts/rebuild_pipeline.py`: 293 открытые вакансии прошли scoring, для eligible Djinni-вакансий заполнены location/work_format из публичного JobPosting JSON-LD, выполнен semantic matching; итог: 3 `already_applied`, 289 `not_eligible`, 1 `semantic_review` (кандидат требует ручного выбора CV), 1 заявка подготовлена и отправлена;
- `matches_search_profile` теперь учитывает структурированные location/work_format, а exclude-ключевые слова проверяются по названию роли и компании, а не по всему описанию (устранён false negative из-за слова «support» в тексте вакансии);
- DOU RSS подключён после явного согласия пользователя: `DOU_AUTOMATION_CONSENT=true`, scheduler каждые 10 минут читает Djinni и DOU (150 постингов за цикл, 2 адаптера). DOU-заголовки разбираются на роль/компанию/локацию/формат, `external_job_id` извлекается из пути URL, HTML описания очищается;
- по DOU подготовлена Application #4 (`Machine Learning Engineer`, `ready_for_submission`), но submit-адаптера для DOU нет: заявка ожидает ручной отправки и не считается поданной.

Диагностика низкого yield на Djinni (2026-12-04) и исправления:

- точное совпадение с RoleProfile блокировало смежные роли; добавлены `Data Scientist` и `Data Engineer` (спецификация разрешает не ограничиваться точным названием);
- обязательные термины извлекаются по контексту (`app/requirements.py`): пункты «preferred / nice to have / would be a plus» больше не блокируют вакансию; C#/.NET/Azure/Go и т.п. проверяются по исходному тексту;
- ключевые слова поисковых профилей сравниваются по границам слов, поэтому `rag` не совпадает с `average`/`storage`;
- выбор CV приоритизирует CV, привязанное к прямо указанной роли; при неуверенном выборе создаётся `draft`, а не `ready_for_submission`;
- порог автоотправки настраивается через `AUTONOMOUS_AUTO_SUBMIT_MIN_SCORE` (по умолчанию 80). Вакансии с `score >= порога` и уверенным semantic match отправляются автоматически; подходящие вакансии ниже порога создаются как `draft` и отправляются в Telegram;
- Telegram-уведомления включаются через `TELEGRAM_ENABLED=true`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (канал `@name` или числовой id группы). Если Telegram не настроен, уведомление остаётся в in-app Notification и цикл не прерывается;
- контролируемый прогон 2026-12-04: отправлены Application #6 (`Data Scientist`) и #11 (`Senior Data Scientist (LLM)`) с подтверждением `?applied=ok`; #7 и #9 переведены Djinni в `needs_attention` из-за несоответствия профиля требованиям площадки.
- Дополнительно 2026-12-08: Djinni submit stage распознаёт обязательные вопросы рекрутера. Если ответ нельзя подтвердить фактами, заявка переводится в `needs_attention`, вопросы сохраняются в notes и Notification, пустые/выдуманные ответы не отправляются; остальные готовые заявки продолжают обрабатываться. Отправка #19 и #20 остановлена именно по этой причине, #21 отправлена и подтверждена `?applied=ok`.
- Submit stage сериализован отдельным PostgreSQL advisory lock (`SUBMISSION_LOCK_KEY`), чтобы scheduler и ручной `POST /api/agent/run` не могли одновременно выбрать и отправить одну и ту же заявку.
- Срочное исправление 2026-12-08: `run_once()` теперь под тем же lock повторно прогоняет **все сохранённые открытые вакансии** через scoring/matching, а не только 150 постингов текущего RSS-цикла. Это устранило ситуацию, когда подходящая вакансия уже лежала в БД, но заявка по ней не создавалась. Полный проход 1910 вакансий занимает около 40 секунд и идемпотентен.
- `reevaluate_drafts()` автоматически пересматривает созданные ранее Djinni-draft'ы и повышает их до `ready_for_submission` только при текущем score >= 80, совпадении с SearchProfile, `semantic=MATCHED` и пройденных hard constraints. В цикле 2026-12-08 так были повышены #5, #8, #12, #14.
- `candidate_evidence_terms()` проверяет hard constraints по объединённым фактам всех пяти CV и подтверждённых CandidateFacts, а не только по ранжируемому CV. Плюральные технические термины канонизируются (`agents`→`agent`, `embeddings`→`embedding`, `transformers`→`transformer`). Для CV, явно привязанного к роли, технический floor может опираться на общий технический охват кандидата, если в самом CV этот инструмент не перечислен.
- `DjinniSubmitAdapter` теперь работает только с `form#apply_form`. Раньше при отсутствии формы отклика он мог принять скрытую форму «Сповістити про проблему» за анкету и показать ложный вопрос `flag_msg`. Добавлены отдельная классификация неактивной вакансии (`DjinniVacancyInactive`) и распознавание страницы «профіль не відповідає вимогам» без формы.
- Итог контролируемого прогона 2026-12-08 после исправлений: подтверждённо отправлены #5 (`Senior Data Engineer / Data Analyst`), #12 (`Data Engineer`), #24 (`AI developer (Middle)`); всего 9 Djinni-заявок в статусе `submitted`. #8 оказалась неактивной вакансией, #14/#25/#27 Djinni закрыл из-за требований профиля (язык/локация/опыт), это platform-level ограничение, а не ошибка отправки. Ложное уведомление по #8 (`flag_msg`) исправлено и переведено в acknowledged.
- Повторная диагностика после исправлений: среди Djinni-вакансий без заявки больше нет ни одной одновременно `score>=80`, hard-constraint eligible и подходящей под SearchProfile. Остаются 1193 `not_eligible`, 687 не-Djinni и 3 eligible без подходящего SearchProfile (в основном отсутствует подтверждённая remote-локация/формат).
- 2026-12-11: кнопка `Run cycle` получила видимый progress-блок: spinner, таймер, статус текущего run и блокировка повторного запуска. После завершения показывается человекочитаемая сводка (sources, postings, stored vacancies, prepared, promoted, submission).
- 2026-12-11: Telegram включён для chat id `410506812` и бота `@Vacanci_agent_bot`. Ежечасно в начале часа scheduler отправляет отчёт за предыдущий час: новые вакансии/публикации, релевантные заявки, количество в серой зоне, отправленные заявки, draft/needs_attention, уведомления и список отправленных вакансий. Отчёт формируется из PostgreSQL (`app/reports.py`), не из памяти процесса.
- 2026-12-11: при создании новой Application с `match_confidence` в диапазоне `0.50–0.79` сразу отправляется отдельное сообщение «СЕРАЯ ЗОНА» с вакансией, компанией, локацией, score, уверенностью, выбранным CV, статусом и ссылкой. Диапазон настраивается `TELEGRAM_GREY_ZONE_MIN/MAX`; дубли исключены, потому что сообщение привязано к однократному созданию Application.
- Для numeric chat id Telegram требует, чтобы пользователь хотя бы раз открыл бота и нажал `/start`; иначе Bot API возвращает `400 chat not found`. После `/start` отправка идёт без дополнительных настроек.
- 2026-12-11: добавлен мониторинг чатов Djinni (`app/djinni_chat.py`). Отдельный scheduler-loop опрашивает `https://djinni.co/my/inbox/?bucket=awaiting` каждые `DJINNI_CHAT_POLL_SECONDS` (по умолчанию 60 секунд), поэтому уведомление приходит почти сразу, не дожидаясь 15-минутного цикла вакансий. Полная сверка всех диалогов выполняется каждые `DJINNI_CHAT_FULL_SYNC_MINUTES` (по умолчанию 15 минут) и дополнительно при старте.
- 2026-12-11: сообщения сохраняются в PostgreSQL (`djinni_chat_threads`, `djinni_chat_messages`, `djinni_chat_monitor_state`) с уникальным `external_id` сообщения Djinni, поэтому повторные опросы не создают дублей. При первом успешном опросе существующая история молча помечается как baseline, чтобы не засыпать Telegram старыми диалогами. Каждое новое входящее сообщение после baseline отправляется в Telegram один раз; при сбое отправки оно остаётся в очереди `alert_required=true, notified_at IS NULL` и повторяется на следующем опросе.
- 2026-12-11: Telegram-уведомление о сообщении содержит компанию, рекрутера, вакансию, отправителя, время Djinni, текст сообщения и прямую ссылку `https://djinni.co/my/inbox/<thread>/#last`. Агент никогда не отвечает в чате автоматически.
- 2026-12-11: доступ к persistent Playwright profile сериализован внутри процесса через loop-local lock, чтобы chat-monitor и отправка заявок не открывали Chromium с одним user-data-dir одновременно.
- 2026-12-11: ежечасный Telegram-отчёт дополнен строкой «Новых входящих сообщений Djinni» — количество новых входящих сообщений после baseline (исторические диалоги в статистику не попадают).
- 2026-12-11: исправлена статистика серой зоны. Раньше `match_confidence` сохранялся только при создании новой Application, поэтому 38 из 39 старых заявок не попадали в отчёт. Добавлен backfill (`app/grey_zone.py`): для каждой заявки без confidence берётся лучший ELIGIBLE-score из уже сохранённых `semantic_matches` и дописывается в `notes` как `match_confidence=...`. Backfill выполняется в каждом цикле и после первого прохода становится no-op.
- 2026-12-11: ежечасный отчёт теперь показывает `🟡 В серой зоне 0.50–0.79: N новых · M активных`, где M — текущее число не-submitted заявок (draft/ready_for_submission/needs_attention) с confidence в диапазоне, а не только созданных за последний час.
- 2026-12-11: исправлена ложная fuzzy-идентификация Djinni-публикаций. Раньше все вакансии без имени работодателя попадали в одну компанию `Unknown company`, и `SequenceMatcher` связывал несовместимые роли: например, `AI Engineer` → `QA Engineer` с similarity 0.909, после чего публикация навсегда оставалась в `pending_review` без vacancy. Теперь fuzzy-сопоставление отключено для placeholder-компаний и требует хотя бы одного общего смыслового слова в названиях (`roles_compatible`).
- 2026-12-11: добавлен `scripts/repair_pending_postings.py` для восстановления уже накопленных `pending_review` публикаций: он перечитывает публичную Djinni-страницу (JSON-LD: компания, title, description, location, work_format), создаёт или связывает корректную вакансию и подтверждает публикацию. По умолчанию dry-run, запись только с `--apply`.
- 2026-12-11: ежечасный отчёт теперь показывает `📨 Готовы к отправке вручную: N` и список таких заявок. Это закрывает слепую зону DOU: заявки в статусе `ready_for_submission` не попадали ни в «отправленные», ни в серую зону, потому что для DOU нет submit-адаптера.
- 2026-12-11: добавлен второй обязательный порог автоотправки `AUTONOMOUS_AUTO_SUBMIT_MIN_CONFIDENCE=0.60`. Даже при score ≥ 80 заявка не получает `ready_for_submission`, если semantic confidence ≤ 0.60; дополнительная проверка стоит и в submit-стадии. Это соответствует требованию владельца отправлять только вакансии с уверенностью выше 0.6.
- 2026-12-11: восстановлено 19 Djinni-публикаций из `pending_review` (включая `783546` → WEBXLOO), создано 16 вакансий и 3 связаны с существующими. Pipeline подготовил 4 заявки: `#41 AI Data Engineer / NovaPay` и `#43 Middle Data Engineer / Inforce` отправлены; `#40 AI Engineer / Codebridge` и `#42 Strong Junior Data Engineer / Dataforest` требуют ответов на вопросы рекрутера.
- 2026-12-11: для исторических grey-zone заявок один раз отправляется консолидированная Telegram-сводка с application id, вакансией, компанией, confidence, score, статусом и ссылкой. Она не дублирует заявки, по которым уже было отправлено немедленное уведомление, и защищена Notification dedupe key `grey_zone_backfill_digest`.

Ключевые точки кода для продолжения:

- `app/djinni_submission.py` — submit stage, классификация страницы и переходы статусов;
- `app/scheduler.py` — периодический вызов orchestrator и submit stage;
- `app/autonomy.py` — ingestion, enrichment, scoring, semantic matching и подготовка Application/cover letter; advisory lock удерживается на выделенном autocommit-соединении;
- `app/sources/djinni_details.py` — извлечение location/work format из публичного JobPosting JSON-LD;
- `app/sources/djinni_browser.py` — отдельный Playwright adapter, безопасные stop-условия и `classify_application_page`;
- `app/cover_letter.py` — короткие письма из подтверждённых фактов;
- `app/requirements.py` — контекстное извлечение обязательных терминов: пункты «nice to have / preferred / would be a plus» не считаются обязательными, а C#/.NET/Azure/Go и т.п. распознаются по исходному тексту;
- `app/telegram.py` — best-effort уведомления в Telegram-канал/группу для вакансий, которые не отправляются автоматически;
- `scripts/rebuild_pipeline.py` — идемпотентный rebuild + полный прогон всех открытых вакансий по pipeline;
- `app/main.py` — `POST /api/agent/run` (ingestion + submit) и ручные статусы;
- `web/app.js` и `web/index.html` — отображение статусов, cover letter и рейтинга пяти CV;
- `scripts/inspect_djinni_application.py` — read-only диагностика реального DOM без отправки;
- `tests/test_autonomy_lock.py`, `tests/test_djinni_browser.py`, `tests/test_djinni_details.py` — regression-тесты lock, классификации страницы и enrichment.

Рекомендуемый порядок продолжения:

1. Djinni-канал считать проверенным end-to-end; не менять профиль ради обхода требований вакансии и не подставлять ложную локацию или зарплатные ожидания.
2. Заявку #119 (`Senior AI Engineer`) оставить в `semantic_review` до ручного выбора CV: semantic margin между первым и вторым CV ниже настроенного порога.
3. DOU RSS уже подключён и работает по расписанию. Следующий шаг по DOU — решить, нужен ли authenticated submit-адаптер, или заявки остаются на ручную отправку.
4. Для Work.ua/robota.ua/LinkedIn не реализовывать scraping без подтверждённого machine-readable endpoint; допустимый путь — adapter входящих уведомлений (email/Telegram) с извлечением прямой ссылки на вакансию.
5. Для заявки #4 (DOU) выполнить ручную отправку и подтвердить её через `POST /api/applications/{id}/confirm-submission`.

### 7.5 Форматы документов

Базовые результаты генерации сохранять в Markdown для прозрачности и редактирования.

До загрузки CV в PostgreSQL seed-механизм обязан проверять наличие обязательных разделов и минимальную содержательную полноту каждого из пяти файлов. Seed не должен принимать короткий project-only документ как `ResumeProfile`. После seed в БД должен попадать полный текст именно соответствующего Markdown-файла, без потери разделов или подмены специализации.

Предусмотреть экспорт в:

- DOCX;
- PDF, если доступен надёжный способ конвертации в окружении.

Сами резюме первоначально считаются drafts, не автоматически утверждёнными пользователем.

Создавать отдельный файл для каждой версии. Не перезаписывать предыдущие версии без явного решения.

## 8. Управление целевыми ролями

Создать таблицу RoleProfile.

Хранить:

- canonical_title;
- aliases;
- description;
- priority;
- enabled;
- associated_resume_profile_id.

Использовать следующий перечень ролей:

### Priority 1

- Applied AI Engineer
- Generative AI Engineer
- AI/ML Engineer
- LLM Engineer
- Agentic AI Engineer
- AI Integration Engineer
- Machine Learning Engineer

### Priority 2

- Recommendation Systems Engineer
- RAG Engineer
- AI Search Engineer
- AI Data Engineer
- AI Platform Engineer
- AI Inference Engineer

### Priority 3

- Forward Deployed Engineer
- AI Technical Lead

Не ограничивать поиск точным названием вакансии. Использовать aliases и описание задач.

## 9. Источники вакансий

Предусмотреть таблицу JobSource:

- id;
- name;
- base_url;
- enabled;
- priority;
- collection_method;
- notes.

Первая конфигурация:

1. Djinni
2. DOU
3. LinkedIn
4. robota.ua
5. Work.ua

Пока реализовать только структуру и возможность вручную добавлять публикации.

Не запускать автоматический scraping без изучения доступных способов интеграции, API и правил площадок.

В будущем разные источники будут реализовываться через отдельные adapters.

## 10. API

Предусмотреть минимум следующие группы endpoints:

### Companies
- CRUD компаний;
- поиск по нормализованному названию;
- управление aliases.

### Vacancies
- CRUD вакансий;
- поиск и фильтрация;
- кандидаты на объединение;
- ручное объединение;
- ручное разделение;
- отображение всех публикаций и откликов.

### Vacancy Postings
- добавление публикации;
- обновление описания;
- отметка недоступности;
- привязка к существующей вакансии.

### Applications
- создание отклика;
- смена статуса;
- фиксация факта отправки;
- просмотр истории;
- список заявок без ответа;
- подготовка повторного отклика через другую платформу.

### Candidate Profile
- просмотр структуры профессионального профиля;
- просмотр источников фактов;
- обновление подтверждённых сведений.

### Resume Generation
- список базовых профилей;
- генерация специализированного резюме;
- адаптация под Vacancy;
- просмотр gap analysis;
- экспорт документов;
- история версий.

Все endpoints должны иметь Pydantic schemas и корректную валидацию.

## 11. Предлагаемая структура проекта

Разделить приложение на бизнес-модули:

- `companies`
- `vacancies`
- `postings`
- `applications`
- `job_sources`
- `role_profiles`
- `candidate_profile`
- `resume_generator`
- `llm_providers`
- `shared`

Не создавать монолитный файл с большим количеством несвязанных классов.

Вынести конфигурацию, логирование, database layer и exception handling в отдельные компоненты.

## 12. Тестирование

Создать pytest tests для:

- нормализации названий компаний;
- нормализации ролей;
- дедупликации;
- связывания публикаций;
- ручного merge/split;
- предотвращения случайных повторных откликов;
- создания нескольких Application для одной Vacancy;
- корректного изменения статусов;
- сохранения источников фактов резюме.

Не утверждать, что тесты пройдены, если они не запускались.

## 13. Этапы выполнения

### Stage 0 — Repository discovery

Изучить текущее рабочее окружение.

Проверить, существует ли уже директория проекта и нет ли готового приложения, которое можно безопасно расширить.

Не перезаписывать существующие файлы.

### Stage 1 — Candidate Profile + CV drafts

Проанализировать существующие профессиональные документы.

Создать:

- структурированный Candidate Profile;
- реестр фактов и источников;
- пять базовых специализированных резюме;
- краткий отчёт о неподтверждённых данных и пробелах.

Необходимо использовать как HP-, так и доступные Dell-материалы, соблюдая их evidence status.

### Stage 2 — Backend foundation

Реализовать FastAPI, PostgreSQL, SQLAlchemy, Alembic, основные модели и CRUD API.

### Stage 3 — Vacancy identity and application workflow

Реализовать нормализацию, дедупликацию, публикации разных платформ, историю откликов и правила повторной подачи.

### Stage 4 — Resume management foundation

Реализовать хранение базовых CV, генераций и версий. Предусмотреть provider interface для автоматизации адаптации CV под вакансии. Semantic Vacancy-to-CV Matching Engine реализовывать по последовательности из раздела 7.4.1; до его завершения нельзя считать выбор CV контекстно надёжным.

### Stage 5 — Verification

Проверить структуру, миграции, API и тесты. Если что-то не запускалось, явно отметить это.

## 14. Критерии завершения

MVP должен позволять:

1. Создать компанию.
2. Добавить вакансию.
3. Добавить публикации той же вакансии из нескольких источников.
4. Получить одну каноническую Vacancy с несколькими Posting.
5. Создать первый Application.
6. Зафиксировать дату и способ отправки.
7. Увидеть, что ответа пока нет.
8. Создать второй Application по той же Vacancy после ручного подтверждения.
9. Просматривать историю всех откликов.
10. Хранить пять специализированных базовых CV.
11. Видеть, из каких источников сформирован Candidate Profile.
12. Подготовить CV под отдельную вакансию без добавления неподтверждённых компетенций.

## 15. Отчёт по завершении

Codex должен предоставить:

- архитектуру приложения;
- фактическую структуру директорий;
- список созданных моделей и API;
- описание алгоритма дедупликации;
- описание жизненного цикла вакансии и Application;
- список использованных документов;
- Candidate Profile и пять базовых CV;
- список неподтверждённых фактов;
- результаты тестирования;
- реализованные и отложенные функции.

Не создавать следующую версию архитектуры ради косметических улучшений. Сначала обеспечить работоспособность перечисленных сценариев.
