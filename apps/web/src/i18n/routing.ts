export const locales = [
  'ru',
  'en',
  'ka'
] as const

export type Locale = (typeof locales)[number]

const FALLBACK_DEFAULT_LOCALE: Locale = 'ru'

function resolveDefaultLocaleFromEnv(): Locale {
  const envValue = process.env.NEXT_PUBLIC_DEFAULT_LOCALE
  return isLocale(envValue) ? envValue : FALLBACK_DEFAULT_LOCALE
}

export const defaultLocale: Locale = resolveDefaultLocaleFromEnv()

export function isLocale(value: string | undefined | null): value is Locale {
  return value !== null && value !== undefined && (locales as readonly string[]).includes(value)
}
