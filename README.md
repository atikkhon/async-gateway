# Лабораторная работа 5: Асинхронный шлюз агрегации данных

Проект реализует простой асинхронный API-шлюз на FastAPI. Шлюз принимает список URL, параллельно опрашивает их через aiohttp и возвращает объединенный JSON-ответ.

## Что есть в проекте

- `POST /aggregate` — эндпоинт агрегации.
- 3 стратегии запросов:
  - `fixed` — фиксированное количество параллельных запросов;
  - `timeout_race` — запуск всех запросов сразу с таймаутом;
  - `adaptive` — изменение concurrency по статистике ошибок и времени ответа.
- Локальные aiohttp-эмуляторы внешних API.
- CLI-команда для тестов: `python main.py test --scenario all --repeats 10 --output report/`.
- Сохранение результатов в JSON/CSV.
- Построение графиков через matplotlib.
- Простые pytest-тесты адаптивной логики.

## Установка

```bash
python -m venv .venv
```

Windows PowerShell:

```bash
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Установка зависимостей:

```bash
pip install -r requirements.txt
```

## Запуск сервиса

```bash
python main.py server
```

После запуска сервер будет доступен по адресу:

```text
http://127.0.0.1:8000
```

Документация Swagger:

```text
http://127.0.0.1:8000/docs
```

## Проверка POST /aggregate

Можно отправить запрос через Swagger или через curl.

Пример:

```bash
curl -X POST "http://127.0.0.1:8000/aggregate" ^
  -H "Content-Type: application/json" ^
  -d "{\"urls\":[\"https://jsonplaceholder.typicode.com/todos/1\",\"https://jsonplaceholder.typicode.com/todos/2\"],\"strategy\":\"fixed\",\"max_concurrent\":3,\"timeout_sec\":5}"
```

Для Linux/macOS лучше использовать такой вариант:

```bash
curl -X POST "http://127.0.0.1:8000/aggregate" \
  -H "Content-Type: application/json" \
  -d '{"urls":["https://jsonplaceholder.typicode.com/todos/1","https://jsonplaceholder.typicode.com/todos/2"],"strategy":"fixed","max_concurrent":3,"timeout_sec":5}'
```

## Запуск встроенной тестовой системы

```bash
python main.py test --scenario all --repeats 10 --output report/
```

После выполнения появится папка `report/`:

- `results.json` — полные ответы агрегации;
- `results.csv` — таблица метрик;
- `time_by_strategy.png` — среднее время выполнения;
- `adaptive_concurrency_c.png` — изменение concurrency в сценарии C;
- `success_failed.png` — успешные и неуспешные запросы;
- `report.md` — текстовый отчет.

## Запуск pytest

```bash
pytest
```

## Сценарии тестирования

- Сценарий A: все API быстрые, ошибок нет.
- Сценарий B: один API отвечает медленно, остальные быстрые.
- Сценарий C: часть API периодически возвращает ошибки 500/503.

## Структура проекта

```text
async_gateway_lab/
├── app/
│   ├── api.py
│   ├── client.py
│   ├── emulators.py
│   ├── models.py
│   ├── stats.py
│   ├── strategies.py
│   └── tester.py
├── tests/
│   └── test_adaptive.py
├── main.py
├── requirements.txt
└── README.md
```
