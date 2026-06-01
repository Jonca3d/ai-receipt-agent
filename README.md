# ReceiptFlow AI

**ReceiptFlow AI** — интеллектуальная система персонального учёта расходов. Она принимает чеки и связанные с покупками сообщения из разных источников, извлекает структурированные данные о покупках, категоризирует позиции, проверяет корректность итогов и сохраняет результат в базу данных.

## Особенности

- **Гибкий LLM-бэкенд**: локальные модели через Ollama или облачные через [OpenRouter](https://openrouter.ai/).
- **Локальная обработка данных**: OCR (PaddleOCR), embeddings (Ollama), PostgreSQL и Qdrant могут работать локально; при OpenRouter в облак уходят только запросы к LLM.
- **Human-in-the-Loop (HITL)**: Система запрашивает подтверждение пользователя, если не уверена в результате (например, не совпадает итоговая сумма или низкая уверенность в категории).
- **Обучаемость**: Система запоминает исправления пользователя и сохраняет успешные паттерны чеков в Qdrant.
- **Поддержка множества источников**: Telegram, VK, Discord, Email, Web, CLI (в планах).

## Режимы LLM

### Ollama (по умолчанию)

Локальные модели без внешних API для LLM. Подходит для полностью офлайн-сценария (кроме загрузки моделей).

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
```

### OpenRouter

Облачные модели для классификации, извлечения и категоризации. OCR (PaddleOCR) и embeddings для Qdrant по-прежнему через локальный Ollama.

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OLLAMA_BASE_URL=http://localhost:11434
EMBEDDING_MODEL=nomic-embed-text
```

Модели задаются в `config/models.yaml` в секциях `ollama` и `openrouter`.

## Требования

- Docker и Docker Compose
- Python 3.11+ (для локальной разработки)
- **Ollama** — обязателен при `LLM_PROVIDER=ollama`; также нужен для embeddings (Qdrant) в любом режиме
- **OpenRouter API key** — при `LLM_PROVIDER=openrouter`

## Запуск

1. Склонируйте репозиторий.
2. Скопируйте `.env.example` в `.env` и настройте переменные окружения.
3. Запустите сервисы через Docker Compose:

```bash
docker compose up postgres qdrant ollama -d
```

### CLI

```bash
python main.py --text "Магазин ... ИТОГО 100.00"
python main.py --image ./receipt.jpg --debug
```

CLI выполняет полный пайплайн с HITL (при расхождении итога, ошибках JSON или низкой уверенности в категориях), затем показывает итог и запрашивает финальное подтверждение. После подтверждения результат сохраняется в PostgreSQL (или SQLite) и паттерн чека с успешными промптами — в Qdrant.

Переменные окружения: `DATABASE_URL`, `QDRANT_URL`, `LLM_PROVIDER`, `OPENROUTER_API_KEY`, `EMBEDDING_MODEL`, `OLLAMA_BASE_URL` (см. `.env.example`).

## Структура проекта

- `config/` — конфигурационные файлы (категории, пороги, модели).
- `src/receiptflow/` — исходный код приложения.
  - `interfaces/` — схемы и адаптеры.
  - `ocr/` — сервис распознавания текста (PaddleOCR).
  - `asr/` — сервис распознавания речи (Whisper).
  - `llm/` — клиенты Ollama/OpenRouter и шаблоны промптов.
  - `agents/` — узлы графа обработки.
  - `graph/` — LangGraph workflow.
  - `services/` — бизнес-логика (калькуляции, нормализация, БД).
  - `db/` — модели PostgreSQL и миграции.
  - `api/` — FastAPI endpoints.
- `tests/` — unit и integration тесты.

## Разработка

Для локальной разработки установите зависимости:

```bash
uv pip install -e .[dev]
```

Запуск тестов:

```bash
pytest
```
