# API proxy (Next.js Route Handler)

Этот модуль проксирует все запросы на `/api/*` к Django API, чтобы:
- клиент всегда работал с same-origin (без CORS),
- исключить редирект-петли из-за trailing slash,
- сохранить единый базовый URL для API на сервере.

## Где находится
- Реализация: [route.ts](./%5B...path%5D/route.ts)

## Принцип работы
- Route Handler принимает запросы на `/api/*`.
- Запрос прозрачно проксируется на Django (`API_BASE_URL`).
- Заголовки `host`/`connection` удаляются.
- Ответ возвращается как есть (без gzip-заголовков, чтобы избежать рассинхронизации).

## Настройки
- `API_BASE_URL` — базовый URL Django API.
- По умолчанию: `http://127.0.0.1:8000`.

## Почему без trailing slash
Next.js может редиректить URL с `/` на URL без `/`,
а Django — обратно. Поэтому на фронте используем URL без trailing slash,
а Django принимает оба варианта.

## Проверка
- `curl -I http://localhost:3000/api/catalog/experiences`
- ответ должен быть `200 OK` без 301/308.
