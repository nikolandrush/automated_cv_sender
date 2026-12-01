# PROJECT PORTFOLIO REPORT (Master CV)

**Как читать отчёт**
- Метод: поверхностный анализ (README, структура, точки входа, импорты, git-история). Приложения не запускались, секреты не читались.
- **Даты** — время изменения файлов и даты git-коммитов. Других источников нет, используем их как период работы.
- **Роль** (по твоему уточнению): в проектах, где есть твои коммиты, вся часть, связанная с AI/ML, на тебе. В остальных проектах участие по коду определить нельзя, поэтому они помечены «роль уточнить».
- **Тип проекта** (по твоему правилу): `_softeco/` и `MeYes/` — проекты в рамках работы в компании SoftTeco, заказчик не называется; `my pr/` — личные; `cyber_pol/` — украинский государственный контур. В тексте заказчики не названы: реальные имена остались только в строке «Папка».
- В описаниях различаются **реализованный PoC/прототип** и **подтверждённое развёртывание**: слова «deployed», «production» используются только при наличии доказательств в репозитории (для RAG-проектов и крипто-чата их нет).
- Технологии в списках подтверждены кодом. Если библиотека только в зависимостях, это отмечено отдельно.
- Не охвачены этим проходом: `1_expoplatform` (ai-event-assistant, rag-service), `news_forecasting`, `job_place`, `MeYes`, `Stargazer/test_LangChain`, `ttopt-master` (чужая библиотека), `Reu La La` (чужой репозиторий), `gpt_chat_internal_prog`, `ukr_korp`, `тестовое`, `test_api`, `test_twsk_mobidev`, `my_tests`.

## Оглавление
| # | Проект | Тип | Период |
|---|---|---|---|
| 1 | Verbit-классификатор: классификация судебных стенограмм | SoftTeco | фев – мар 2025 |
| 2 | Insurance RAG-бот (PoC) | SoftTeco | мар 2025 |
| 3 | Logistics RAG-бот (PoC) | SoftTeco | мар – апр 2025 |
| 4 | Image QC toolkit (папка `1_deepx`) | SoftTeco | июнь 2022 – июнь 2023 |
| 5 | HR-бот на spaCy | SoftTeco | дек 2021 – фев 2022 |
| 6 | Tax-данные для RAG (Ирландия) | SoftTeco | окт – дек 2024 |
| 7 | Парсер каталога партнёров | SoftTeco | июнь 2023 |
| 8 | Крипто-чат (прототип) | личный | авг 2023, мар – апр 2025 |
| 9 | Cyber Police: тестовое CSV → Elasticsearch → Vue | гос. контур | янв 2023 |
| 10 | Cyber Police: анализ Telegram-корпуса | гос. контур | янв – апр 2023 |
| 11 | Cyber Police: исследования по дрону | гос. контур | фев 2023 |
| 12 | Cyber Police: сбор данных Prozorro | гос. контур | июнь – окт 2023 |
| — | Gravum Assistant (`palanga66-added`) | SoftTeco, вклад неизвестен | апр 2022 |
| — | nlp_hak, fish | см. конец | |

---

## 1. Классификация судебных стенограмм (локальные LLM)
Папка: `_softeco/legal_project_classification` (git `verbit`). Тип: SoftTeco, заказчик legal-tech. **Период: 25 фев – 11 мар 2025** (git: 28 фев – 11 мар; архивы и упаковка до 2 апр). Git: 72 коммита, твоих 22 (тесты, слияние меток и авторов, структура репозитория), остальные от коллеги. Роль: AI/ML-часть на тебе (по твоему правилу).

**Overview.** Система принимает два файла стенограммы судебного заседания (текст + реплики по авторам), склеивает их в абзацы и размечает каждый абзац как `legal_question`, `legal_answer` или `other`. Задача — автоматизировать черновик протокола. Классификатор работает локально (Ollama), без внешних API. Проект прошёл путь от ранних LLM-экспериментов к гибридному пайплайну на эмбеддингах и правилах с проверкой качества.

**Архитектура**
- Ранний этап (корень `legal_project_classification/`): классификация скользящим окном через GPT-3.5 (LangChain), варианты с перекрытием окон, разметка `Events_Tagging_Anon.xlsx`, скрипты подготовки входных JSON, расчёт метрик.
- Итоговый репозиторий: `main.py` (CLI, Docker `python:3.11-slim`) → `preproc.py` (слияние абзацев) → `local_classifier.py` (граф на **LangGraph**: выбор кандидатов по косинусной близости к эмбеддингам классов `nomic-embed-text`, затем «double-check» с контекстным окном и необязательной проверкой LLM) → `metric_calculation.py` (accuracy, precision/recall, F1 micro/macro, classification report). Отдельно `classifier.py` на `ChatOllama` (qwen2.5:7b, smollm2:1.7b).

**Технологии.** Python, LangChain, LangGraph, Ollama (qwen2.5:7b, smollm2, nomic-embed-text), эмбеддинги + cosine similarity, scikit-learn, Docker, Levenshtein; OpenAI GPT-3.5 (ранние версии). langsmith только в зависимостях.

**Ключевые задачи:** сравнение LLM-классификации и гибридного подхода; подготовка и слияние размеченных данных; метрики качества; контейнеризация.
**Результат:** значение F1 = **0,886** взято из README репозитория (раздел Model Performance). Это среднее по семи парам файлов «стенограмма + авторы» (отдельные значения от 0,809 до 0,929). Тип усреднения F1 (micro / macro / weighted) и использованная LLM в README не указаны и неизвестны; независимого подтверждения в репозитории нет (см. Technical Clarifications, TC-1).

**Resume (EN)**
**Court Transcript Paragraph Classification (Local LLMs)** · Role: AI/ML Engineer · Feb–Mar 2025
*Overview:* Pipeline that merges court-hearing transcripts and classifies paragraphs into legal question, legal answer and other, combining embeddings, rule-based validation and locally hosted LLMs.
*Key Contributions:* Compared window-based LLM classification with a LangGraph embedding pipeline with LLM verification; prepared labelled data and an evaluation harness (scikit-learn F1/report); containerised the solution for offline execution on Ollama models.
*Stack:* Python, LangChain, LangGraph, Ollama (Qwen2.5), embeddings, scikit-learn, Docker.
*Results:* Average F1 of 0.886 across seven transcript pairs, as reported in the project README (averaging type and LLM configuration not specified).

---

## 2. RAG-ассистент поддержки клиентов страховой компании (PoC)
Папка: `_softeco/insurance_arab` (git `rfx-poc-chat-bot-demo-for-gulf-takaful-insurance`). Тип: SoftTeco, PoC для тендера (RFX). **Период: 18–20 мар 2025** (архивы до 2 апр). Git: первый коммит от коллеги, твой коммит «add projekt» 20 мар. Роль: AI/ML-часть на тебе.

**Overview.** Многоязычный (английский/арабский) чат-бот для страховой компании региона Персидского залива. Отвечает на вопросы по FAQ и сайту компании, ведёт диалог по подаче страхового случая по автомобилю (запрос фото документов, оценочной стоимости, назначение времени осмотра, выдача номера заявки) и умеет читать текст с изображений.

**Архитектура.** Flask API: `/chat` (определение языка `langdetect` → поиск 3 ближайших фрагментов в FAISS → промпт с контекстом и историей → GPT-3.5), `/ocr` (Tesseract). Индексация: `.docx` FAQ и веб-страницы → чанкинг (`RecursiveCharacterTextSplitter`) → OpenAI embeddings → FAISS. Логи диалогов в CSV. Фронтенд React/Vite (shadcn). Сценарий подачи claim задан промптом, а не агентной логикой.

**Технологии.** Python, Flask, LangChain, OpenAI (чат и embeddings), FAISS, Tesseract (pytesseract), langdetect, React, Vite. Docker и деплой в папке не найдены.

**Ключевые задачи:** RAG-пайплайн по документам и сайту; многоязычные ответы; OCR-приём документов; клиентский сценарий «claim»; логирование.
**Результат:** реализованный PoC (код API, собранный FAISS-индекс, тестовые скрипты, логи диалогов); метрик качества нет. **Развёртывание не подтверждено:** в репозитории нет Docker, CI, AWS-конфигураций и скриптов деплоя, сервер запускается как Flask dev-сервер (`debug=True`). Единственный след публикации — адрес размещённого демо во фронтенде (git-версия); работало ли оно, неизвестно (TC-3).

**Resume (EN)**
**Insurance Customer-Support RAG Chatbot (PoC)** · Role: AI/ML Engineer · Mar 2025
*Overview:* Multilingual (EN/AR) RAG assistant for a Gulf-region insurer: answers policy questions from FAQs and the company site and guides users through a vehicle-claim flow, with OCR for document photos.
*Key Contributions:* Implemented a LangChain RAG pipeline (ingestion, chunking, OpenAI embeddings, FAISS retrieval); added language detection and prompt-driven EN/AR responses; integrated Tesseract OCR via a REST endpoint; built a Flask API with chat logging.
*Stack:* Python, Flask, LangChain, OpenAI API, FAISS, Tesseract, React, Vite.
*Status:* Proof of concept; no production deployment or client usage is claimed.

---

## 3. RAG-ассистент по внутренним документам логистической компании (PoC)
Папка: `_softeco/STALogistics RFX`. Тип: SoftTeco, PoC для тендера (RFX). **Период: 19 мар – 1 апр 2025.** Git нет. Роль: уточнить.

**Overview.** Чат-бот для сотрудников логистической компании по внутренним политикам и нормативным документам (FAQ для новичков, политики конфиденциальности, инцидентов и доставки, перевозки опасных грузов, постановление правительства). Документы автоматически синхронизируются из Google Drive, индекс можно пересобрать по запросу. Архитектурно это вторая реализация той же схемы, что в проекте 2, но с интеграцией Drive и GPT-4.

**Архитектура.** Flask API (`/chat`: langdetect → FAISS top-3 → GPT-4; `/update-vectors`), `text_loader.py` (Google Drive API, service account), `vectorizer.py` (DOCX/PDF/TXT → чанки → OpenAI embeddings → FAISS), логирование диалогов; React 19 + Vite + Tailwind. Файлов развёртывания (Docker, CI, AWS-конфигурации, скрипты) нет; архив `dev@18.207.3.101` идентичен `STALogistic.zip` (те же исходники), поэтому деплой на AWS не подтверждён.

**Технологии.** Python, Flask, LangChain, OpenAI GPT-4 + embeddings, FAISS, Google Drive API, pypdf/docx2txt, React, Vite, Tailwind.

**Результат:** реализованный PoC, запускаемый локально (Flask `debug=True`, фронтенд обращается к `localhost:8000`); метрик нет. Развёртывание не подтверждено (TC-3).

**Resume (EN)**
**Logistics Knowledge-Base RAG Chatbot (PoC)** · Role: *to be confirmed* · Mar–Apr 2025
*Overview:* RAG assistant answering employee questions from company policies and regulations synced from Google Drive.
*Key Contributions:* Built an ingestion pipeline (Google Drive API → DOCX/PDF loaders → chunking → OpenAI embeddings → FAISS) with an on-demand re-index endpoint; implemented retrieval-augmented answering with GPT-4; delivered a Flask API and React/Vite chat UI.
*Stack:* Python, Flask, LangChain, OpenAI GPT-4, FAISS, Google Drive API, React, Tailwind.
*Status:* Proof of concept, run locally; no production deployment or client usage is claimed.

---

## 4. Image QC toolkit (контроль качества датасетов изображений)
Папка: `_softeco/1_deepx` (по твоему указанию, все подпапки — один проект): `abkmnhs`, `QC-dev`, `pen-marker`, `nail`, `blur`, `outlier_detector`, `my_outlier_detect`, `otd`, `image_manager`, `cleaner_set`, `dataset`. Тип: SoftTeco. **Период: июнь 2022 – июнь 2023** (самые ранние файлы — июнь 2022, git-коммиты `abkmnhs` и `QC-dev` — 15 фев 2023; даты 2024 на `.h5` — следы копирования). Роль: AI/ML-часть на тебе (есть твои коммиты).

**Overview.** Набор инструментов для автоматической проверки больших датасетов изображений перед их использованием: фильтры по содержимому (ногти, фото с маркером), детекция размытых кадров, поиск выбросов и аномалий, кластеризация, утилиты загрузки и очистки. Модули объединены в репозиторий `QC-dev` (cleaner_set, clustering, filters, image_manager). `otd` — изучение смежной темы (диагностика кожных образований) на чужих репозиториях и датасетах.

**Архитектура**
- Фильтры-классификаторы: transfer learning на ResNet152 (`abkmnhs`, `nail`: замороженный backbone, Dense 1024-1024-512, 2 класса, обучение локально и в Colab) и VGG16 (`pen-marker`, варианты с custom-слоями).
- Выбросы: `ImageSimilarity` (разница, aHash, гистограммы, эмбеддинги sentence-transformers), `alibi-detect OutlierAE` (автоэнкодер), IsolationForest с `roc_auc_score`; отдельный PyTorch-автоэнкодер; визуализации и отчёты.
- Размытие: адаптация Multiscale Blurry-Image-Detector и датасета RealBlur (чужой код, степень своих правок неясна).
- Данные: выгрузка из БД и Azure Blob Storage (SQLAlchemy, base64 → файлы, ресайз albumentations), удаление чёрных кадров.

**Технологии.** Python, TensorFlow/Keras, PyTorch, scikit-learn, alibi-detect, sentence-transformers, OpenCV, Pillow, albumentations, SQLAlchemy, Azure Blob Storage, Google Colab. Azure Databricks — только в заметках.

**Результат:** обученные веса `model_nails.h5`, `model_best*.h5`. В имени одного файла указана точность 1.00, метрики в логах не подтверждены.

**Resume (EN)**
**Image Dataset Quality-Control Toolkit** · Role: AI/ML Engineer · mid-2022 – mid-2023
*Overview:* Computer-vision toolkit for automated QC of large image datasets: CNN content filters, blur detection, outlier detection and clustering, with data access from Azure Blob Storage and SQL.
*Key Contributions:* Trained transfer-learning classifiers (ResNet152, VGG16) to filter images by content; built outlier detection with convolutional autoencoders, perceptual-hash/embedding similarity and Isolation Forest; adapted open-source blur detection; implemented utilities for database export, resizing and cleaning.
*Stack:* Python, TensorFlow/Keras, PyTorch, scikit-learn, alibi-detect, sentence-transformers, OpenCV, Azure Blob Storage, SQLAlchemy.

---

## 5. HR-бот на spaCy
Папка: `_softeco/ml-hr-chat`. Тип: SoftTeco, внутренний проект компании. **Период: 24 дек 2021 – 2 фев 2022**; `proposal.docx` — 10 мая 2023. Роль: уточнить.

**Overview.** Чат-бот для корпоративного Google Chat, отвечающий сотрудникам на типовые HR-вопросы (отпуск, английский язык, офис). Нестандартный подход: вместо классификатора интентов обучена кастомная NER-модель spaCy, где «сущности» — это темы вопросов; по найденной метке бот выдаёт заранее подготовленный ответ. Если тема не найдена, просит перефразировать.

**Архитектура.** `train.py` (дообучение `ru_core_news_sm` 3.2 на размеченных вопросах → `model/`), `ml_hr.py` (загрузка модели и выбор ответа), `hr_doc.py` (словарь ответов), `api.py`/`api_2.py` (Flask-webhook для Google Chat, асинхронные ответы через Google API). LLM не используется.

**Технологии.** Python, spaCy (обучение NER), Flask, Google Chat API.

**Resume (EN)**
**Internal HR Q&A Bot** · Role: *to be confirmed* · Dec 2021 – Feb 2022
*Overview:* HR assistant for a corporate Google Chat space that maps employee questions to HR topics with a custom-trained spaCy NER model and returns curated answers.
*Key Contributions:* Trained a custom spaCy NER pipeline (Russian base model) to detect HR intents; built a Flask webhook integration with the Google Chat API.
*Stack:* Python, spaCy, Flask, Google Chat API.

---

## 6. Подготовка корпуса налоговых данных для RAG (Ирландия)
Папка: `_softeco/Tax_Copilot`. Тип: SoftTeco. **Период: 15 окт 2024 (образцы), 12–18 дек 2024 (парсинг).** Роль: уточнить.

**Overview.** Проект собирает и структурирует ирландские налоговые источники для будущего налогового ассистента. Источников три: решения Tax Appeals Commission, текст VAT Consolidation Act 2010 и справочные страницы Revenue по НДС. Содержимое только налоговое (в основном НДС), не юридические документы в целом. LLM/RAG-части в папке нет: проект закончился этапом подготовки данных (названия `task_67`/`task_68` указывают на две отдельные задачи парсинга).

**Что реализовано**
- `parse_67`: сверка Excel-базы решений трибунала с сайтом, добавление новых решений (requests, BeautifulSoup, openpyxl, pandas), скачивание страниц (Selenium).
- `parse_68`: разбор оглавления акта в иерархию Part → Chapter → Section (`law_data.json`, 22 части), сохранение страниц разделов (`parsed_sections/`), несколько итераций парсеров.
- `example`: образцы HTML-страниц руководства по НДС.

**Технологии.** Python, requests, BeautifulSoup, Selenium, pandas, openpyxl, JSON.

**Resume (EN)**
**Tax-Law Corpus Preparation for an RAG Assistant (Ireland)** · Role: *to be confirmed* · Oct–Dec 2024
*Overview:* Collected and structured Irish tax sources (tribunal determinations, VAT Act, Revenue guidance) as the data foundation for a tax-domain AI assistant.
*Key Contributions:* Built scrapers (requests, BeautifulSoup, Selenium) for incremental updates of a determinations database; parsed the VAT Act into a Part/Chapter/Section JSON hierarchy with per-section page extraction.
*Stack:* Python, BeautifulSoup, Selenium, pandas, openpyxl.

---

## 7. Датасет партнёров e-commerce-платформы (веб-скрапинг)
Папка: `_softeco/web_scrub`. Тип: SoftTeco. **Период: 20–27 июн 2023.** Роль: уточнить.

**Overview.** Небольшая задача по сбору данных: построить датасет агентств-партнёров публичной e-commerce-платформы из её онлайн-каталога. Результат — таблица около 1 090 партнёров с 14 полями (название, сайт, страна, рейтинг, отзывы, бейджи, тип, описание, услуги, клиенты и др.). Работа заняла около недели и прошла несколько версий: первый полный проход 20 июня, затем доработки парсера (очистка эмоджи, паузы между запросами, вариант без `while`), итог в `final/`.

**Устройство.** Обход до 500 страниц поиска → ссылки на карточки → загрузка карточки через ScraperAPI с рендерингом JS → разбор BeautifulSoup → pandas → CSV.

**Технологии.** Python, requests, BeautifulSoup, pandas, ScraperAPI.

**Resume (EN)**
**Partner Directory Data Collection** · Role: *to be confirmed* · Jun 2023
*Overview:* Built a dataset of ~1,090 e-commerce agency partners by scraping a public partner directory.
*Key Contributions:* Implemented paginated crawling with JS rendering through a scraping API; parsed profile pages (ratings, services, clients, badges) and exported structured CSV.
*Stack:* Python, requests, BeautifulSoup, pandas, ScraperAPI.

---

## 8. Крипто-чат (прототип)
Папка: `my pr/my_chat_agregator_cripto`. Тип: личный проект. **Период: август 2023 (ранние файлы), основной код 19 мар – 2 апр 2025.** Git нет, есть `my_cripto_chat.zip` (2 апр 2025, те же файлы; более старых архивов не найдено).

**Overview.** Прототип веб-приложения с пятью тематическими чатами по блокчейн-аналитике. Интерфейс и серверные эндпоинты всех пяти чатов существуют, но **функциональность у них одинаковая**: темы различаются только названием и приветствием. Единственная содержательная возможность — перевод запроса пользователя в GraphQL-запрос с помощью LLM (срабатывает на ключевые слова «найди», «токен», «сеть» и т. п.). **Работа с реальными блокчейн-данными через чат не подтверждена:** адрес GraphQL в коде — публичный тестовый сервис, а схема в промпте описывает токены (`Token`/`allTokens`), которой этот сервис не соответствует; в логе чата (23–24 мар 2025) только приветствия и подсказки. Рядом лежат отдельные исследования данных (цены бирж, свопы DEX), с чатом не связанные.

**Чем должны были заниматься пять чатов.** Формального описания замысла в репозитории нет. Ниже интерпретация по названиям, по отдельному документу-источнику знаний на каждую тему (переменные `*_DOC_ID`, Google Drive) и по соседним папкам; подтверждения не имеет:
- **Entity Resolution:** сопоставление блокчейн-адресов с реальными субъектами (определение владельцев).
- **Trading Facilitation:** поддержка торговли: рыночные данные, свопы (согласуется с `cripto_ccxt` и `cripto_the_graph`).
- **Security Monitoring:** мониторинг рисков и подозрительной активности (в схеме токена есть поле `score`).
- **AI-to-AI:** взаимодействие между ИИ-агентами (назначение по коду неясно).
- **Almagest Copilot:** ассистент под названием Almagest (что это за продукт, по репозиторию неясно).

**Что реализовано (по коду).**
- FastAPI: пять пар GET/POST эндпоинтов (создаются в цикле), история сообщений в `chats.csv`, служебный эндпоинт `/update-vectors` с Bearer-токеном.
- Маршрутизация по ключевым словам: запрос с ключевыми словами идёт в `GraphQLQueryGenerator` (LangChain `PromptTemplate | OpenAI`, схема и примеры в промпте, `GraphQLAPIWrapper`), остальное получает типовую подсказку.
- React 19 + Vite + Tailwind (shadcn/Radix): пять вкладок чатов, обращение к `localhost:8000`.

**Заготовки (не используются в ответах).** `/update-vectors` читает `.docx` из Google Drive по каждой теме и считает эмбеддинги OpenAI (`ada-002`) в pickle, но результат нигде не читается при ответе; готовых векторов в проекте нет. **Embeddings при ответах не используются.**

**Отдельные исследования.** `cripto_ccxt`: сбор свечей через ccxt (Kraken, XRP/USD 4h; заметки про HitBTC/BitMart). `cripto_the_graph`: пулы и свопы Camelot в SQLite, ноутбуки.

**Технологии.** Python, FastAPI, LangChain, OpenAI API, GraphQL, Google Drive API, React, Vite, Tailwind, pandas. В исследовательских скриптах: ccxt, gql, SQLite.

**Результат:** прототип интерфейса и API; генерация GraphQL реализована в коде, её результативность на реальных данных не подтверждена.

**Resume (EN)**
**Blockchain Analytics Chat (Prototype)** · Role: Author (personal project) · Mar–Apr 2025 (earlier prototype Aug 2023)
*Overview:* Prototype multi-chat web app exploring LLM-generated GraphQL queries for blockchain data; five themed chat interfaces share the same backend logic.
*Key Contributions:* Implemented LLM text-to-GraphQL query generation (LangChain, OpenAI) with the schema and examples in the prompt; built a FastAPI backend with per-chat endpoints, a token-protected admin endpoint and CSV chat history; built a React/Vite/Tailwind multi-chat UI; prototyped an OpenAI-embeddings ingestion step over Google Drive documents (not wired into answering); wrote separate research scripts for exchange price history (ccxt) and DEX swaps (The Graph → SQLite).
*Stack:* Python, FastAPI, LangChain, OpenAI API, GraphQL, React, Vite, Tailwind, pandas, SQLite, ccxt.
*Status:* Prototype; no production use and no results on live blockchain data are claimed.

---

## 9. Cyber Police: тестовое «CSV → Elasticsearch → Vue»
Папка: `cyber_pol/test_task`. Тип: тестовое задание (украинский государственный контур). **Период: 13–16 янв 2023.**

**Overview.** Тестовое по формулировке из ноутбука: поднять Elasticsearch, прочитать CSV (таблица клиентов магазина, 21 запись), представить строки словарями по заголовку, загрузить в индекс и вывести данные таблицей на фронтенде. Бэкенд-часть доведена до загрузки в Elasticsearch, фронтенд остался заготовкой (стандартный шаблон Vue без таблицы).

**Устройство.** Ручной парсинг CSV (запятые в полях ломали `read_csv`) → ноутбук с разбором в dict/DataFrame → JSON → `data_loader.py` (`elasticsearch` + `bulk`, индекс `jsoninsert_python3`) → `vue-spa/`.

**Технологии.** Python, pandas, Elasticsearch (клиент, bulk), Vue + webpack (заготовка).
**EN:** в резюме максимум одной строкой: «Implemented a CSV → JSON → Elasticsearch bulk-indexing pipeline with a Vue frontend scaffold (test assignment).»

---

## 10. Cyber Police: анализ Telegram-корпуса (`text_analize`)
Тип: государственный контур. **Период: 23 янв – 3 апр 2023** (основной код 30 янв – 3 фев; последний скрипт 3 апр).

**Overview.** Исследование методов поиска связанных сообщений в большом корпусе Telegram (дамп PostgreSQL ≈ 9,7 ГБ, таблица `messages`) на русском и украинском. Для заданного сообщения берутся все сообщения за ±1 месяц и ранжируются двумя способами: по семантической близости и по пересечению именованных сущностей. Итог — набор прототипов для сравнения подходов, без оформленного сервиса и метрик.

**Устройство.** Предобработка (лемматизация, стоп-слова, местоимения) + векторное сходство spaCy `ru_core_news_lg`; NER на MITIE (ru/uk модели) и spaCy (ru/uk); выборка из PostgreSQL (`psycopg2`, pandas); локально подготовлены word2vec/GloVe-модели.

**Технологии.** Python, spaCy, MITIE, PostgreSQL, pandas, word2vec/GloVe.

**Resume (EN)**
**Telegram Corpus Text-Similarity and NER Analysis (RU/UK)** · Role: *to be confirmed* · Jan–Apr 2023
*Overview:* Prototype toolkit for finding semantically related messages in a large Telegram corpus in Russian and Ukrainian.
*Key Contributions:* Implemented text preprocessing and vector similarity with spaCy; built entity-overlap similarity with MITIE and spaCy NER for RU/UK; queried a large PostgreSQL dump by time window.
*Stack:* Python, spaCy, MITIE, PostgreSQL, pandas, word embeddings.

---

## 11. Cyber Police: исследования по аэросъёмке (`dron`, `dron_video`, «Фото с Дрона»)
Тип: государственный контур (по твоему указанию, один проект). **Период: 17–21 фев 2023** (съёмка и скриншоты 17–18 фев, ноутбуки 19–21 фев).

**Overview.** Исследовательские эксперименты вокруг анализа аэрофотосъёмки: 4 видео DJI (около 12 ГБ), фото с дрона и файл координат (район Киева). В коде две линии: (1) сшивка спутниковой карты по координатам через Google Static Maps (адаптация публичного скрипта); (2) поиск почти-дубликатов изображений: эмбеддинги предобученной модели **BiT** + LSH (random-projection hash tables) по примеру из документации Keras на датасете `tf_flowers`. Файл `flower_model_bit_0.96875` — загруженная предобученная модель из этого примера, а не обученная тобой. На самих кадрах с дрона модель в ноутбуках не применялась, детекции объектов нет.

**Технологии.** Python, TensorFlow/Keras (загрузка SavedModel, эмбеддинги), BiT, LSH, tensorflow-datasets, Pillow, Google Maps Static API.
**EN:** одна строка для раздела research: «Prototyped aerial-imagery workflows: satellite-tile stitching by coordinates and near-duplicate image retrieval using pretrained BiT embeddings with LSH (Python, TensorFlow).»

---

## 12. Cyber Police: сбор данных Prozorro
Папка: `cyber_pol/prozoro_corruption_detect` (git). Тип: государственный контур. **Период: 28 июн – 19 окт 2023** (единственный git-коммит 28 июн 2023, твой). Роль: AI/ML и скрапинг на тебе.

**Overview.** Проект собирает данные о госзакупках ПО для информационной безопасности (коды ДК 021:2015) с портала Prozorro для последующего анализа на признаки коррупции. Реализован только сбор и подготовка данных: анализа, моделей или скоринга в коде нет. Выход — таблицы договоров 2022–2024 годов (заказчик, поставщик, суммы, даты, статус, названия лотов).

**Устройство.** Двухэтапный Selenium-скрапер (Firefox): перебор кодов закупок из `codes.csv` → ссылки в `links.csv` → разбор страницы каждого договора в CSV; поиск по ЕРДПОУ; первый вариант на requests/BeautifulSoup; пошаговый README для запуска.

**Технологии.** Python, Selenium, BeautifulSoup, requests, pandas.

**Resume (EN)**
**Public Procurement Data Scraper (Ukraine)** · Role: Author · Jun–Oct 2023
*Overview:* Selenium-based pipeline that collects Ukrainian public-procurement contracts for security software into structured datasets for analysis.
*Key Contributions:* Built a two-stage scraper (search by procurement codes, then contract page extraction) with Selenium and pandas; added search by company registry code and CSV/Excel exports with a run guide.
*Stack:* Python, Selenium, BeautifulSoup, requests, pandas.

---

## Не включено в основные разделы
- **Gravum Assistant** (`_softeco/palanga66-added-…`): учёт чеков и расходов, около 100 AWS Lambda на Node.js, веб-админка React/TypeScript + Amplify, мобильное приложение React Native; все файлы датированы 19 апр 2022. Это код компании или заказчика. Следов твоей работы нет, в CV не включать без подтверждения.
- **nlp_hak** (20 фев 2023): участие в хакатоне (по твоему уточнению). В папке только датасеты по войне (CSV) и ноутбук с чтением. В CV максимум строка об участии.
- **fish** (янв – фев 2024): HTML-страница с имитацией экрана блокировки и `save_passcode.php`. Не инженерный результат, в CV не включать; по твоей версии это данные для другого проекта.
- **Чужие репозитории:** `ttopt-master` (библиотека ttopt, твои правки: 2 файла бенчмарка, май 2023), `Reu La La/rue-rds-develop` (DS-репозиторий заказчика, 2021) — только разбор материалов.

---

## Сводка технологий (топ-30)
Технологии сгруппированы по значимости для AI/ML-резюме. Все подтверждены кодом, если не отмечено иначе.

| # | Технология | Категория | Проекты | Как использовалась |
|---|---|---|---|---|
| 1 | LangChain | LLM framework | 1, 2, 3, 8 | RAG-цепочки, промпты, text-to-GraphQL, Ollama |
| 2 | LangGraph | Workflow | 1 | Граф этапов классификатора |
| 3 | OpenAI API (GPT-3.5/4, embeddings) | LLM | 1 (ранний этап), 2, 3, 8 | Ответы, эмбеддинги |
| 4 | Ollama (Qwen2.5, SmolLM2, nomic-embed) | Локальные LLM | 1 | Классификация, эмбеддинги без внешних API |
| 5 | RAG-архитектура | Паттерн | 2, 3 (8 — заготовка) | Индексация → retrieval → генерация |
| 6 | FAISS | Векторный поиск | 2, 3 | Локальный индекс |
| 7 | Эмбеддинги + cosine similarity | NLP/ML | 1, 4, 10 | Классификация, выбросы, поиск похожих |
| 8 | Prompt engineering | LLM | 1, 2, 3, 8 | Сценарий claim, генерация GraphQL |
| 9 | spaCy | NLP | 5, 10 | Кастомный NER, RU/UK, similarity |
| 10 | MITIE | NLP | 10 | NER ru/uk |
| 11 | TensorFlow/Keras | DL | 4, 11 | Transfer learning (ResNet152, VGG16), автоэнкодеры, BiT |
| 12 | PyTorch | DL | 4 | Автоэнкодер |
| 13 | alibi-detect | ML | 4 | OutlierAE |
| 14 | scikit-learn | ML | 1, 4 | Метрики, IsolationForest |
| 15 | OpenCV / Pillow / albumentations | CV | 4 | Предобработка, чистка |
| 16 | Tesseract OCR | OCR | 2 | Распознавание документов |
| 17 | Flask | Backend | 2, 3, 5 | API ботов, webhook |
| 18 | FastAPI | Backend | 8 | Чаты, auth |
| 19 | React + Vite + Tailwind | Frontend | 2, 3, 8 | Интерфейсы чатов |
| 20 | Docker | DevOps | 1 | Контейнеризация CLI |
| 21 | Google Drive / Chat API | Интеграции | 3, 5, 8 | Ингест документов, бот |
| 22 | Azure Blob Storage | Облако | 4 | Источник изображений |
| 23 | PostgreSQL (psycopg2, SQLAlchemy) | БД | 4, 10 | Дамп сообщений, выгрузка изображений |
| 24 | Elasticsearch | Поиск | 9 | Bulk-индексация |
| 25 | GraphQL (LLM-генерация запросов) | LLM / Web3 | 8 | Генерация запросов по схеме и примерам (прототип; выполнение на реальных данных не подтверждено) |
| 26 | ccxt | Данные | 8 | История цен (отдельные исследовательские скрипты) |
| 27 | Selenium | Скрапинг | 6, 12 | Динамические страницы |
| 28 | BeautifulSoup / requests | Скрапинг | 6, 7, 12 | Парсинг HTML |
| 29 | pandas / openpyxl | Данные | почти везде | Подготовка данных, Excel |
| 30 | LSH / BiT | CV/ML | 11 | Near-duplicate search (по туториалу) |

AWS (Lambda, Cognito, Amplify) в профиль не вошёл: только в чужом коде Gravum.

---

## Вопросы, оставшиеся открытыми
(Вопросы про авторство AI/ML-части, происхождение blur/otd, подтверждение F1 и развёртывание RAG-проектов сняты: см. Technical Clarifications.)

1. **Проекты 6 и 7:** какова была цель (налоговый RAG, сбор данных для лидогенерации) и что с данными стало дальше? Можно ли добавить результат (объём данных, использование)?
2. **Проект 4 (Image QC):** какие модули ты обучал и что именно дало результат (метрики моделей `abkmnhs`, `pen-marker`, выбросы)? В имени одного файла указана точность 1.00, подтвердить нечем.
3. **Проект 5 (HR-бот):** кто готовил обучающие данные и работал ли бот в реальном чате?
4. **Крипто-чат (проект 8):** что такое «Almagest Copilot» и для чего задумывались темы AI-to-AI и Security Monitoring? Нужна ли формулировка замысла в резюме?
5. **Cyber Police (9–12):** как называть заказчика в резюме (нейтрально: «public sector / law-enforcement») и что делалось с данными Prozorro дальше?
6. **Gravum:** был ли вклад в этот репозиторий? Если нет, исключаем.
7. **nlp_hak:** название хакатона, роль, результат.

---

## Файлы с секретами в папках (только пути, содержимое не читалось)
`insurance_arab/.env`, `insurance_arab/backend/.env`, `insurance_arab/o.ridchenko.pem`, `STALogistics RFX/credentials.json`, `STALogistics RFX/service_account_key.json`, `ml-hr-chat/hr_bot.pem` и `creds/`, `my_chat_agregator_cripto/backend/.env`, `cyber_pol/dron/credentials.txt`, `UAV_key.pem`, `UAV_PK.ppk`. В ноутбуке `cyber_pol/dron/Untitled2.ipynb` встроен API-ключ Google Maps. Перед любой публикацией кода их нужно убрать, ключи отозвать.

---

# Technical Clarifications

Дата проверки: 23 ноя 2026. Проверены только четыре вопроса, остальной отчёт не пересматривался. Файлы не запускались и не изменялись. Авторство AI/ML-части не выясняется (подтверждено тобой). Везде различаю: **подтверждено исходниками**, **не подтверждено**.

## TC-1. Классификация судебных стенограмм: откуда F1 = 0,886

**Источник числа (подтверждено).** Только `verbit/README.md`, раздел «Model Performance». Число добавлено коммитом `4fe35701` («Add average F1 score to README summary», 10 мар 2025, автор — коллега, не ты). В таблице 7 пар файлов «стенограмма + авторы», значения 0,809 – 0,929. Среднее арифметическое семи значений — 0,88623, то есть равно заявленному.

**На чём считалось (подтверждено по коду и данным).**
- 7 пар соответствуют 14 файлам в `verbit/input/` (все ID из таблицы там есть).
- Эталонная разметка — поле `kind` в абзацах стенограммы (например, 1031 вхождение в `78641637.json`). Файл авторов содержит только 19. Значения вне трёх классов приравниваются к `other`.
- Предсказание — поле `class`, которое выставляет `EmbeddingParagraphClassifier` (`src/local_classifier.py`, `main.py`).
- Расчёт — `ClassificationAnalyzer` / `MetricsCalculator` (`src/metric_calculation.py`, scikit-learn). Классы в метрике: `legal_question`, `legal_answer`, `other`.
- Классификатор не обучается: embeddings + правила + LLM. Разделения train/test в коде нет.

**Не установлено.**
- Какой именно вариант F1 усреднён: код считает micro, macro и weighted, README не уточняет.
- С какой LLM получены числа: по умолчанию в коде `smollm2:1.7b` + `nomic-embed-text`, README указывает, что тестировали `qwen2.5:7b`.
- Подбирались ли правила и пороги на этих же 7 парах (из репозитория не видно).

**Подтверждение помимо README: нет.**
- `output/` пуст.
- Поиск по репозиторию и родительской папке значений 0,8862 и 0,8889 находит только README.
- В git-истории число появляется единственным коммитом.
- Сохранённые промежуточные результаты родительской папки относятся к более ранним экспериментам (метки `Question/Answer/Other`). Для справки, при сопоставлении с `kind` я получил: `classified_output_8.json` (200 абзацев) micro-F1 0,69, macro 0,65; `classified_output_9.json` (712 абзацев) micro 0,63, macro 0,60. Это не итоговый пайплайн, поэтому ни подтверждением, ни опровержением 0,886 не является.

**Для резюме:** формулировка «Average F1 0.886 (per project README, 7 transcript pairs)» допустима. Без пометки источника лучше не использовать.

## TC-2. Image QC Toolkit: происхождение blur и otd

Проверялись только эти подпапки.

### `blur/`
| Компонент | Происхождение | Что видно |
|---|---|---|
| `Blurry-Image-Detector-main/` | Сторонний репозиторий (README и LICENSE от 19 янв 2022; оригинальный архив лежит рядом). | Сравнение с архивом: `Train_main.py` — 29 изменённых строк, `Test_main.py` — 87. `Test_main_for_Roma.py` в оригинале отсутствует, это новый файл. Содержимое правок не анализировалось. |
| `Based on Multiscale/blur_detect.py` | Сторонняя реализация метода Golestaneh & Karam (CVPR 2017), статья процитирована в заголовке файла. | Оригинала для сравнения нет, объём правок определить нельзя. |
| `RealBlur/` | Сторонний датасет (архив `RealBlur-master.zip`). | — |
| `estimate_blur/estimate_blur.py` | Происхождение не установлено (1,3 КБ, OpenCV-утилита: ресайз до ≈2 МП, градации серого, порог 100). | Признаков стороннего кода в файле нет; авторство не подтверждено документами. |
| `from_dima_net/` (`train.py`, `predict.py`, `train_from_nail.py`, `predict_from_nail.py`, `part_of_cod.py`) | Keras-скрипты (TensorFlow, `train_test_split`, GlobalAveragePooling, Dense). Имена `*_from_nail` указывают на то, что они построены на коде классификатора ногтей. Суффикс `dima` в названии намекает на код коллеги, подтверждения в файлах нет. | Датированы 10 янв – 5 июн 2023. Рядом датасеты `blur_2`, `blur_mole`, `good_mole`. |
| `pretrain/` | Структура (`utils/` от 19 янв 2022) совпадает с оригинальным репозиторием. `train.py` (3,7 КБ, 11 янв 2023) — вариант его обучающего скрипта. | Сравнение не выполнялось. |

### `otd/`
| Компонент | Происхождение | Что видно |
|---|---|---|
| `otd_python/` | Репозиторий организации заказчика (git remote указывает туда). Объём истории: 163 коммита, 18 мая 2021 – 15 фев 2023. Авторы: Nan Chen, cyberbass, Nan, vladkudravtsev. **Ни одного коммита от тебя.** | Локальные изменения: неотслеживаемые `config/config` и `output/`. Каталоги `inp/` и `output/` пусты, результатов запусков нет. |
| `templates.zip`, `workdir-…zip` (15 мар 2023) | Данные и рабочий каталог этого инструмента (калибровки, конфиги). | Не код. |
| `otd-python-mannual_v6.pdf`, `An_SVM_Framework…pdf` | Сторонние документы. | — |
| `otd_translate.odt` | Происхождение и авторство не установлены. | Содержимое не читалось. |
| `JAAL-Net-main`, `Skin_Lesion_Detection_Deep_Learning-master` (2018) | Сторонние репозитории. | Правок не искал. |
| `skin-lesion-segmentation-main/` | Сторонний ноутбук. Есть `…_orig.ipynb` и изменённый `Skin Lesion Segmentation.ipynb`. | Из 19 кодовых ячеек различаются 5: импорты, пути к датасету ISBI2016, настройка `ImageDataGenerator` и генераторов данных. По этим ячейкам правки сводятся к адаптации путей и загрузки данных под локальный датасет, нового модельного кода я не видел. |
| `dataset/` | Публичные датасеты (ISIC, ISBI 2016, HAM). | — |

**Итог.**
- Своя реализация в `blur` и `otd` **не подтверждена**. Документально подтверждаются:
  - адаптация датасета и обучающих/тестовых скриптов стороннего Blurry-Image-Detector;
  - Keras-скрипты `from_dima_net`, построенные на коде классификатора ногтей;
  - запуск и конфигурация `otd_python` (локальные неотслеживаемые файлы);
  - правки путей и генераторов данных в ноутбуке сегментации.
- `otd` корректнее описывать как исследование смежной области и тестовые запуски инструмента заказчика. В резюме не заявлять собственную реализацию детекции меланомы.
- `blur`: допустимо «adapted an open-source blur detector (Blurry-Image-Detector, multiscale blur detection) and trained Keras blur classifiers on project data». Заявлять «разработал» без ссылки на открытую основу нельзя.

## TC-3. Insurance RAG и Logistics RAG: свидетельства развёртывания

Искал в исходниках, git и архивах (`unzip -l`, `tar -t`, без распаковки): Dockerfile, docker-compose, YAML/CI, shell-скрипты, nginx/systemd/Procfile, Terraform/serverless/buildspec, обращения к хостам.

| Признак | Insurance RAG | Logistics RAG |
|---|---|---|
| Dockerfile, docker-compose | Нет | Нет |
| CI/CD, YAML, `.sh`, nginx, systemd, Procfile, IaC, AWS-конфигурации | Нет (в репозитории и в архивах `insurance_arab.zip`, `git_v5.tar.gz`) | Нет (в `STALogistic.zip`, `STALogistic2.zip`, `dev@18.207.3.101`) |
| Сервер | Flask `app.run(host="0.0.0.0", port=5000, debug=True)` (встроенный dev-сервер, без gunicorn/WSGI) | Flask `app.run(host="0.0.0.0", port=8000, debug=True)` |
| Адрес API во фронтенде | **В git-версии** `frontend/src/App.jsx` указывает на размещённый демо-адрес на dev-домене компании (`/chat`, `/ocr`). Изменение внесено твоим коммитом `e376d89` от 20 мар 2025. | `http://localhost:8000/chat` (локальный) |
| Тесты | Скрипты `test_csv.py`, `test_ocr.py` обращаются к `localhost:5000` | — |
| Артефакты | В git закоммичены собранный FAISS-индекс (`vector_store/index.faiss`, `index.pkl`), `chat_logs.csv` | В `backend/` есть `chat_logs.csv`, `downloaded_docs/` |

**Подтверждено исходниками:**
- Insurance RAG: фронтенд настроен на внешний демо-адрес, то есть в какой-то момент предполагалась (или была) публикация демо на сервере компании.
- Оба проекта запускаются как локальные Flask-сервисы с `debug=True`.

**Не подтверждено (только предположение, в отчёт как факт не включать):**
- Что демо по этому адресу действительно работало, и когда.
- Что Logistics RAG разворачивался на AWS. Основание — имя архива `dev@18.207.3.101` (формат `user@IP`) и `.pem`-файлы в соседних папках. Архив побайтно идентичен `STALogistic.zip`, внутри те же исходники, без файлов развёртывания.
- Что проекты кто-либо использовал, кроме разработки (в репозиториях доказательств нет, не выясняю).

## TC-4. Крипто-чат: пять тематических чатов

**Реализовано (подтверждено кодом и логом).**
- Пять эндпоинтов REST создаются в цикле для списка `entity-resolution`, `trading-facilitation`, `security-monitoring`, `ai-to-ai`, `almagest-copilot`. У каждого свой GET (история сообщений) и POST.
- Фронтенд (React) показывает пять вкладок чатов и общается с `localhost:8000`.
- История сообщений по чатам пишется в `chats.csv` (38 записей, 23–24 мар 2025).
- Приветствия различаются только названием темы.

**Общая логика, одинаковая для всех пяти чатов.** Ответ на запрос строится в зависимости от слов: если в тексте есть слова из списка («найди», «покажи», «токен», «сеть», `score`, `symbol`, `chainId`), запрос уходит в LLM-генератор GraphQL (`OpenAI` через LangChain), иначе возвращается типовая подсказка. **Различий в поведении между темами нет:** схема GraphQL, примеры, промпт и список ключевых слов общие.

**Заготовки и нереализованное.**
- Векторы по темам: `/update-vectors` принимает отдельный документ Google Drive на каждую из пяти тем и считает эмбеддинги, но результаты не используются при ответе, в `main.py` и генераторе нет чтения. Папки с готовыми векторами (`vectors/`) в проекте нет.
- Темы Trading Facilitation, Security Monitoring, AI-to-AI, Almagest Copilot отдельной функциональности не имеют; различаются только названием.
- Адрес GraphQL в коде — публичный демо-endpoint (`swapi-graphql.netlify.app`, известный тестовый Star Wars API), а в промпте описана схема `Token`/`allTokens`, которой этот сервис не соответствует. Подтверждения того, что LLM-запросы выполнялись против реальных данных токенов, в проекте нет. Для этого запроса нужно подставить собственный endpoint.
- В логе `chats.csv` нет ни одного ответа с результатом GraphQL: только приветствия («привет»), вопросы вроде «что ты умеешь делать?» и подсказки. Больше всего записей у `entity-resolution` (27 вопросов), затем `almagest-copilot` (5). Ответы «привет» в этих двух чатах указывают на более раннюю версию обработчика.
- Рядом лежат отдельные исследования (`cripto_ccxt`, `cripto_the_graph`), с чатом в одной цепочке не связанные.

**Для резюме:** «text-to-GraphQL generation with LangChain/OpenAI and a multi-chat FastAPI + React prototype» допустимо. Тематические чаты, RAG по документам и анализ ончейн-данных как реализованные заявлять нельзя.

## Влияние на основной отчёт
Выводы TC-1, TC-3 и TC-4 внесены в разделы 1, 2, 3 и 8 и в английские Resume-описания этих проектов (раздел Technical Clarifications сохранён как обоснование). Выводы TC-2 (blur, otd) в описание проекта 4 пока не переносились: там уже указано, что `blur` и `otd` основаны на чужом коде.
