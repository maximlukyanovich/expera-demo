# Документация проекта

> ⛔ **Проект закрыт 2026-08-28** — документы ниже сохранены как срез знаний. Начинать с PROJECT_CLOSURE.md.

Этот каталог — единое место для продуктовых и инженерных документов.

## Быстрый вход
- [AI_CONTEXT.md](AI_CONTEXT.md) — главная точка входа: контекст и навигация по документации
- [TECHDEBT.md](TECHDEBT.md) — техдолг и компромиссы (что/почему/когда исправить)
- [architecture/CONVENTIONS.md](architecture/CONVENTIONS.md) — соглашения по коду/архитектуре/процессу
- [frontend/UI_UX_SYSTEM.md](frontend/UI_UX_SYSTEM.md) — дизайн-токены, паттерны UI и анимации
- [frontend/TESTING.md](frontend/TESTING.md) — принципы тестирования (anti-brittle)
- **[architecture/DATA_ENVIRONMENTS.md](architecture/DATA_ENVIRONMENTS.md)** — ⚠️ работа с БД и медиа (локально/удалённо)

## Продукт
- [product/PRODUCT.md](product/PRODUCT.md) — продуктовая спецификация v1
- [product/CATALOG_FILTERS.md](product/CATALOG_FILTERS.md) — спецификация фильтров каталога


## Архитектура
- [architecture/TECH_STACK_MONOREPO.md](architecture/TECH_STACK_MONOREPO.md) — стек и структура монорепо
- [architecture/CONVENTIONS.md](architecture/CONVENTIONS.md) — соглашения по коду/архитектуре/процессу
- [architecture/WORKFLOW_PRINCIPLES.md](architecture/WORKFLOW_PRINCIPLES.md) — принципы разработки и anti-drift
- [architecture/DATA_ENVIRONMENTS.md](architecture/DATA_ENVIRONMENTS.md) — работа с БД и медиа по окружениям

## Инфраструктура и деплой
- [infrastructure/DEPLOY_DOCKER.md](infrastructure/DEPLOY_DOCKER.md) — деплой через Docker Compose (актуальный)
- [infrastructure/DEPLOY_SYSTEMD.md](infrastructure/DEPLOY_SYSTEMD.md) — деплой через systemd (не используется, справочно)
- [infrastructure/TROUBLESHOOTING.md](infrastructure/TROUBLESHOOTING.md) — известные ловушки VPS и диагностика

## Фронтенд
- [frontend/UI_UX_SYSTEM.md](frontend/UI_UX_SYSTEM.md) — дизайн-токены, паттерны UI и анимации
- [frontend/TESTING.md](frontend/TESTING.md) — принципы тестирования
- [frontend/WEB_OPTIMIZATION_REFACTOR_PLAN_2026-03-15.md](frontend/WEB_OPTIMIZATION_REFACTOR_PLAN_2026-03-15.md) — план оптимизаций web

## Инструкции (операции и сценарии)
- [guides/flows/client.md](guides/flows/client.md) — клиентский flow (покупка → сертификат → активации)
- [guides/flows/partner.md](guides/flows/partner.md) — партнёрский flow (redeem → статусы → no-show)
- [guides/flows/payments.md](guides/flows/payments.md) — онлайн-оплата (order/payments/webhooks/refund), план MVP
- [guides/ops/support-chat-and-contacts.md](guides/ops/support-chat-and-contacts.md) — работа с SupportFab (Telegram/WhatsApp) и формой обратной связи
- [guides/ops/finance-operations.md](guides/ops/finance-operations.md) — учёт оказанных услуг и операционные финансы
- [guides/ops/service-setup.md](guides/ops/service-setup.md) — как оператор заводит услугу, разделы выбора и цены комбинаций
- [guides/analytics/analytics-playbook.md](guides/analytics/analytics-playbook.md) — GTM/GA4/GSC/Метрика: подключение и проверка без включения индексации

## Правило обновления
- После каждой «логически завершённой» задачи: обновить TODO.md и при необходимости [AI_CONTEXT.md](AI_CONTEXT.md)
- Если появился компромисс: добавить запись в [TECHDEBT.md](TECHDEBT.md) с причиной и приоритетом

## Локальная документация приложений
- Web: [apps/web/docs/](../apps/web/docs/)
- API: [apps/api/docs/](../apps/api/docs/)
