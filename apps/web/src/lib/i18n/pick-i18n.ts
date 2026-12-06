export function pickI18nString(
  map: Record<string, unknown> | Record<string, string> | null | undefined,
  locale: string,
  fallback: string
): string {
  if (!map || typeof map !== 'object') {
    return fallback
  }

  const value = map[locale]
  if (typeof value === 'string' && value.trim().length > 0) {
    return value
  }

  return fallback
}
