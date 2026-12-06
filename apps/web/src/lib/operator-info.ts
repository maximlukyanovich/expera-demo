import type { Locale } from '@/i18n/routing'

export type OperatorInfo = {
  name: string
  address: string
  email: string
  taxId: string
  publicOfferDate: string
  // Дескриптор в банковской выписке (что клиент увидит в списании). Задаётся после
  // онбординга у эквайера; пусто → блок не показывается.
  cardDescriptor: string
}

// Предупреждаем один раз, если в проде не заданы обязательные реквизиты мерчанта —
// иначе они «тихо исчезают» со страниц (плейсхолдеры заменяются пустой строкой).
const warnedKeys = new Set<string>()
function warnIfMissing(key: string, value: string): void {
  if (value || process.env.NODE_ENV !== 'production' || warnedKeys.has(key)) {
    return
  }
  warnedKeys.add(key)
  console.warn(`[operator-info] NEXT_PUBLIC_${key} не задан — реквизит скрыт на публичных страницах`)
}

const FALLBACK_NAME_BY_LOCALE: Record<Locale, string> = {
  ru: 'ИП Максим Лукьянович',
  en: 'Individual Entrepreneur Maxim Lukyanovich',
  ka: 'ინდივიდუალური მეწარმე მაქსიმ ლუკიანოვიჩ',
}

const BCP47_BY_LOCALE: Record<Locale, string> = {
  ru: 'ru-RU',
  en: 'en-GB',
  ka: 'ka-GE',
}

// Нормализует поддерживаемые форматы ввода к ISO 8601 (YYYY-MM-DD),
// который однозначно парсится `Date.parse`. Поддерживает:
// - ISO 8601: 2026-04-15
// - европейский: 15.04.2026 / 15.4.2026 / 5.4.2026
// Всё остальное возвращается без изменений — если не парсится, вызов выше вернёт исходную строку.
function normalizeDateInput(value: string): string {
  const european = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(value)
  if (european) {
    const day = european[1]
    const month = european[2]
    const year = european[3]
    return `${year}-${month.padStart(2, '0')}-${day.padStart(2, '0')}`
  }
  return value
}

// Принимает ISO 8601 (YYYY-MM-DD) или европейский dd.mm.yyyy / d.m.yyyy
// и возвращает локализованную длинную форму даты.
// Если значение пустое или не парсится — возвращается исходная строка как есть,
// чтобы не ронять страницу из-за опечатки в env.
function formatPublicOfferDate(raw: string, locale: Locale): string {
  const trimmed = raw.trim()
  if (!trimmed) {
    return ''
  }

  const normalized = normalizeDateInput(trimmed)
  const timestamp = Date.parse(normalized)
  if (Number.isNaN(timestamp)) {
    return trimmed
  }

  return new Intl.DateTimeFormat(BCP47_BY_LOCALE[locale], {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(timestamp))
}

// Каждая переменная записана явно: Next вшивает в сборку только статические
// обращения `process.env.NEXT_PUBLIC_*`. Вычисляемое имя (`process.env[name]`)
// читается во время работы сервера — на Vercel это срабатывало, а в Docker-образе
// (демо-стенд) переменных при запуске нет, и реквизиты молча пропадали с сайта.
const LEGAL_ADDRESS_BY_LOCALE: Record<Locale, string | undefined> = {
  ru: process.env.NEXT_PUBLIC_LEGAL_ADDRESS_RU,
  en: process.env.NEXT_PUBLIC_LEGAL_ADDRESS_EN,
  ka: process.env.NEXT_PUBLIC_LEGAL_ADDRESS_KA,
}

const LEGAL_ENTITY_NAME_BY_LOCALE: Record<Locale, string | undefined> = {
  ru: process.env.NEXT_PUBLIC_LEGAL_ENTITY_NAME_RU,
  en: process.env.NEXT_PUBLIC_LEGAL_ENTITY_NAME_EN,
  ka: process.env.NEXT_PUBLIC_LEGAL_ENTITY_NAME_KA,
}

// Возвращает данные оператора платформы (ИП) для указанной локали.
// Значения берутся из NEXT_PUBLIC_* env — единый источник для footer, contacts и legal-страниц.
export function getOperatorInfo(locale: Locale): OperatorInfo {
  const suffix = locale.toUpperCase() as 'RU' | 'EN' | 'KA'

  const address = LEGAL_ADDRESS_BY_LOCALE[locale] ?? ''
  const taxId = process.env.NEXT_PUBLIC_LEGAL_TAX_ID ?? ''
  warnIfMissing(`LEGAL_ADDRESS_${suffix}`, address)
  warnIfMissing('LEGAL_TAX_ID', taxId)

  return {
    name: LEGAL_ENTITY_NAME_BY_LOCALE[locale] ?? FALLBACK_NAME_BY_LOCALE[locale],
    address,
    email: process.env.NEXT_PUBLIC_CONTACT_ADMIN_EMAIL ?? 'admin@expera.ge',
    taxId,
    publicOfferDate: formatPublicOfferDate(
      process.env.NEXT_PUBLIC_PUBLIC_OFFER_DATE ?? '',
      locale,
    ),
    cardDescriptor: process.env.NEXT_PUBLIC_CARD_STATEMENT_DESCRIPTOR ?? '',
  }
}

// Плейсхолдеры, которые подставляются в markdown-контент legal-страниц.
// Ключи соответствуют конструкции {{...}} в markdown.
export function buildOperatorReplacements(operator: OperatorInfo): Record<string, string> {
  return {
    'operator.name': operator.name,
    'operator.email': operator.email,
    'operator.address': operator.address,
    'operator.taxId': operator.taxId,
    'publicOfferDate': operator.publicOfferDate,
  }
}
