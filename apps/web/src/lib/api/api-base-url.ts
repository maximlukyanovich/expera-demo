const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8000'

const SERVER_API_BASE_URL =
  process.env.API_BASE_URL ??
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  DEFAULT_API_BASE_URL

export function getApiBaseUrl(): string {
  if (typeof window !== 'undefined') {
    return ''
  }

  return SERVER_API_BASE_URL
}

function normalizeBaseUrl(baseUrl: string): string {
  const trimmed = baseUrl.replace(/\/+$/u, '')
  return trimmed.endsWith('/api') ? trimmed.slice(0, -4) : trimmed
}

export function buildApiUrl(
  path: string,
  params?: Record<string, string | number | undefined>
): string {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const baseUrl = getApiBaseUrl()

  if (baseUrl) {
    const url = new URL(normalizedPath, normalizeBaseUrl(baseUrl))
    if (params) {
      Object.entries(params).forEach(([
        key,
        value,
      ]) => {
        if (value !== undefined) {
          url.searchParams.set(key, String(value))
        }
      })
    }

    return url.toString()
  }

  const url = new URL(normalizedPath, 'http://localhost')
  if (params) {
    Object.entries(params).forEach(([
      key,
      value,
    ]) => {
      if (value !== undefined) {
        url.searchParams.set(key, String(value))
      }
    })
  }

  return `${url.pathname}${url.search}`
}
