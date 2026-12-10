import { tz } from '@date-fns/tz'
import {
  format,
  parseISO,
  type Locale as DateFnsLocale,
} from 'date-fns'
import {
  enUS,
  ka,
  ru,
} from 'date-fns/locale'

/**
 * Часовой пояс сервиса: услуги оказываются в Грузии. В нём даты выводит
 * серверный рендер — у процесса на сервере пояс UTC, и без явного пояса
 * страница без JS и превью ссылок показывали бы время по UTC.
 */
export const SERVICE_TIME_ZONE = 'Asia/Tbilisi'

// Дата без времени (`2026-12-09`) — календарный день, а не момент: читаем её
// сразу в нужном поясе, иначе полночь другого пояса может оказаться соседним днём.
const DATE_ONLY = /^\d{4}-\d{2}-\d{2}$/

export function dateFnsLocale(locale: string): DateFnsLocale {
  if (locale === 'en') return enUS
  if (locale === 'ka') return ka
  return ru
}

/**
 * Форматирует дату шаблоном date-fns в локали интерфейса. Без `timeZone` —
 * в поясе процесса (в браузере — местное время посетителя).
 *
 * В клиентских компонентах с серверным рендером — через `useFormatDate`:
 * он согласует пояс сервера и браузера, иначе гидратация расходится.
 */
export function formatDate(value: string | Date, pattern: string, locale: string, timeZone?: string): string {
  const inZone = timeZone ? tz(timeZone) : undefined
  let date: Date
  if (typeof value === 'string' && DATE_ONLY.test(value)) {
    date = parseISO(value, inZone ? { in: inZone } : undefined)
  } else {
    date = inZone ? inZone(value) : new Date(value)
  }
  return format(date, pattern, { locale: dateFnsLocale(locale) })
}
