# Саппорт: SupportFab и форма обратной связи

Цель: инструкция для команды, как устроены каналы связи и как ими пользоваться.

## 1) Каналы

- **SupportFab** (плавающая кнопка внизу-справа) — быстрые вопросы через
  мессенджеры.
- **Форма обратной связи** на `/contacts` — структурированные обращения
  (refund, партнёрство, общий вопрос) с историей в админке.
- **Email** — дубль на `support@expera.ge` / `hello@expera.ge`
  (см. переменные `NEXT_PUBLIC_CONTACT_*`).

## 2) SupportFab: поведение

- Компонент: `apps/web/src/components/support/support-fab.tsx`.
- `fixed bottom-4 right-4 z-40`; при прокрутке к низу страницы
  автоматически поднимается над футером (ResizeObserver + scroll listener,
  следит за `footer` и `document.body`).
- Иконка: `MessageCircleQuestionMark` на фоне `bg-surface-muted`
  с бордером, как у cookie-баннера.
- Содержимое попапа (Radix Popover) — три ссылки:
  1. Telegram (`NEXT_PUBLIC_CONTACT_TELEGRAM_URL`)
  2. WhatsApp (`NEXT_PUBLIC_CONTACT_WHATSAPP_URL`)
  3. «Заполнить форму» → `/contacts`
- Клик по любой ссылке закрывает попап.
- SupportFab рендерится один раз в `app/[locale]/layout.tsx` после футера.

> Ранее на сайте работал Crisp Live Chat — выпилен, заменён SupportFab.
> Переменные `NEXT_PUBLIC_CRISP_WEBSITE_ID`,
> `NEXT_PUBLIC_CONTACT_CHAT_HOURS`, `NEXT_PUBLIC_CONTACT_CHAT_RESPONSE_TIME`
> оставлены закомментированными в env-шаблонах на случай возврата.

## 3) Форма обратной связи

- Подача: пользователь оставляет сообщение и контакты.
- Тип обращения: `hello`/`support`/`refund`/`partners` — у refund и
  partners свои обязательные поля (ID сертификата/email покупки; название
  компании и т.д.).
- Preselect типа через query-параметр `?type=refund` — после успешного
  сабмита query-параметр сбрасывается.
- В админке: обращение может быть помечено как «решено» + внутренние заметки.

## 4) Операционный чеклист

- Если вопрос про сертификат: просим ссылку/`public_id`.
- Если вопрос про бронирование: уточняем статус активации
  (`activated`/`booking_confirmed`/...).
- Если вопрос про no-show: используем формулировки из Terms/FAQ и
  поясняем правило «подтверждённое бронирование → `no_show` = использовано».
- Refund-обращение направляем на `support@expera.ge` — SLA 14 календарных
  дней, возврат на карту 5–10 рабочих дней.

Связанные документы:
- `../flows/client.md`
- `../flows/partner.md`
