import {
  cookies,
  headers
} from 'next/headers'
import { redirect } from 'next/navigation'

import {
  isLocale,
  type Locale
} from '@/i18n/routing'

const NEXT_LOCALE_COOKIE = 'NEXT_LOCALE'
const FALLBACK_LOCALE: Locale = 'en'

function pickLocaleFromAcceptLanguage(acceptLanguage: string | null): Locale | null {
  if (!acceptLanguage) return null

  // Пример: "en-US,en;q=0.9,ru;q=0.8"
  // Берём порядок из заголовка (он уже сортирован браузером по приоритету).
  const items = acceptLanguage.split(',')
  for (const item of items) {
    const tag = item.split(';')[0]?.trim().toLowerCase()
    if (!tag) continue

    const primary = tag.split('-')[0]
    if (isLocale(primary)) return primary
  }

  return null
}

export default async function RootPage() {
  // Если локаль не указана в URL, выбираем её так:
  // 1) cookie NEXT_LOCALE (если уже установлен)
  // 2) Accept-Language (язык браузера)
  // 3) fallback: en
  const cookieStore = await cookies()
  const cookieLocale = cookieStore.get(NEXT_LOCALE_COOKIE)?.value

  if (isLocale(cookieLocale)) {
    redirect(`/${cookieLocale}`)
  }

  const headerStore = await headers()
  const acceptLanguage = headerStore.get('accept-language')
  const detectedLocale = pickLocaleFromAcceptLanguage(acceptLanguage)

  redirect(`/${detectedLocale ?? FALLBACK_LOCALE}`)
}
