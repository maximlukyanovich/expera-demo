import { ApiError } from '@/lib/api/api-error'

type FetchJsonOptions = Omit<RequestInit, 'body'> & {
  body?: unknown
  /** Потолок ожидания ответа. `0` снимает ограничение. */
  timeoutMs?: number
}

// Запрос, повисший без ответа и без ошибки, оставляет React Query в состоянии
// «загружается» навсегда: список подменяется скелетоном до перезагрузки
// страницы. Такое бывает, когда вкладку уводят в фон посреди запроса —
// соединение обрывается молча. Потолок превращает зависание в обычную ошибку,
// которую хук отработает ретраем.
const DEFAULT_TIMEOUT_MS = 30_000

function withTimeout(signal: AbortSignal | null | undefined, timeoutMs: number): AbortSignal | undefined {
  if (timeoutMs <= 0) {
    return signal ?? undefined
  }

  const timeoutSignal = AbortSignal.timeout(timeoutMs)
  if (!signal) {
    return timeoutSignal
  }

  // `AbortSignal.any` появился не во всех браузерах, до которых мы дотягиваемся:
  // там переданный извне сигнал важнее — его отмену ждёт вызывающий код.
  return typeof AbortSignal.any === 'function'
    ? AbortSignal.any([
      signal,
      timeoutSignal,
    ])
    : signal
}

function getErrorMessage(payload: unknown): string | null {
  if (typeof payload !== 'object' || payload === null) {
    return null
  }

  const maybeDetail = (payload as { detail?: unknown }).detail
  if (typeof maybeDetail === 'string' && maybeDetail.trim().length > 0) {
    return maybeDetail
  }

  const maybeError = (payload as { error?: unknown }).error
  if (typeof maybeError === 'object' && maybeError !== null) {
    const maybeMessage = (maybeError as { message?: unknown }).message
    if (typeof maybeMessage === 'string' && maybeMessage.trim().length > 0) {
      return maybeMessage
    }
  }

  return null
}

export async function fetchJson<T>(
  input: RequestInfo | URL,
  init?: FetchJsonOptions
): Promise<T> {
  const {
    timeoutMs = DEFAULT_TIMEOUT_MS,
    ...requestInit
  } = init ?? {}
  const headers = new Headers(requestInit.headers)

  if (requestInit.body !== undefined && !headers.has('content-type')) {
    headers.set('content-type', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(input, {
      ...requestInit,
      headers,
      signal: withTimeout(requestInit.signal, timeoutMs),
      body: requestInit.body === undefined ? undefined : JSON.stringify(requestInit.body),
    })
  } catch (error) {
    const url = typeof input === 'string' ? input : input.toString()
    const causeMessage = error instanceof Error ? error.message : String(error)
    throw new ApiError(`Network error while requesting ${url}: ${causeMessage}`, 0)
  }

  const contentType = response.headers.get('content-type') ?? ''
  const isJson = contentType.includes('application/json')

  const payload: unknown = isJson ? await response.json().catch(() => null) : null

  if (!response.ok) {
    const message = getErrorMessage(payload) ?? `Request failed with status ${response.status}`

    throw new ApiError(message, response.status, payload)
  }

  return payload as T
}
