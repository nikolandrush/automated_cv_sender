# Техническое задание: Job Search & Application Assistant

## 1. Цель проекта

Разработать персональную систему управления поиском работы, вакансиями, резюме и историей откликов.

Рабочее название: `Job Search Assistant`.

## Текущий статус реализации

| Этап | Статус |
|---|---|
| Stage 0 — Repository discovery | Завершён |
| Stage 1 — Candidate Profile + CV drafts | Завершён |
| Stage 2 — Backend foundation | Реализация завершена; PostgreSQL runtime validation pending |
| Stage 3 — Vacancy identity and application workflow | Implementation complete; PostgreSQL validation pending |
| Stage 4 — Resume management foundation | IN PROGRESS |
| Interview/calendar scheduling foundation | Реализованы provider contract и правила планирования; Google Calendar connector не подключён |
| Stage 5 — Verification | Не начат; включает финальную проверку Stage 0–4 и отложенные PostgreSQL-проверки |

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
| Background Scheduler | Реализован опциональный asyncio scheduler с интервалом 45 минут по умолчанию | Включить после проверки production deployment |
| Agent Orchestrator | Реализован persisted `AgentRun`, ручной запуск `POST /api/agent/run`, DOU RSS ingestion, scoring и подготовка одной Application с evidence-based CV | Добавить реальный authenticated submit channel |
| Vacancy scoring | Реализован evidence-based score endpoint `GET /api/vacancies/{id}/score` с RoleProfile, confirmed facts и CV terms | Настроить пользовательские веса/порог после runtime-валидации |
| Search profiles | Реализованы сохраняемые профили поиска с include/exclude keywords, локацией, форматом работы, min score и привязкой к CV | Настроить пользовательские веса и дополнительные query-параметры Djinni после накопления истории |
| Persistent State | Реализованы миграция `0006`, `AgentRun`, `Notification` | Добавить состояния ответа рекрутера и resume последнего шага workflow |
| Action Policy | Реализована защита от повторной подачи, отсутствующего канала и неподключённого submit adapter | Подключить проверенный adapter конкретной площадки |
| Notification Queue | Реализована PostgreSQL-очередь и API pending/acknowledge | Добавить пользовательский delivery channel |
| Source Adapters | Реализованы ручной JSON adapter, DOU RSS adapter и Djinni RSS adapter; DOU polling защищён явным consent guard | Проверить Djinni ingestion на PostgreSQL и реализовать authenticated submit adapter |
| Application submission | Draft/ready Application сохраняется; Djinni submit adapter подготовлен, но live-подача требует authenticated session и отдельного подтверждения конкретного отклика | Проверить один реальный тестовый отклик через пользовательскую Djinni-сессию; CAPTCHA/MFA/legal consent границы сохраняются |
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

Пока НЕ реализовывать:

- автоматический scraping всех job-платформ;
- автоматическую отправку заявок;
- обход CAPTCHA и защит сайтов;
- браузерную автоматизацию массовой отправки;
- сложную ML/embedding-based дедупликацию;
- отдельный frontend, если backend/API ещё не стабилизирован.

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

Ориентир — 1–2 страницы, если объём релевантного опыта это позволяет.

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

### 7.5 Форматы документов

Базовые результаты генерации сохранять в Markdown для прозрачности и редактирования.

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
