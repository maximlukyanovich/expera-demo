import {
  NextResponse,
  type NextRequest
} from 'next/server'
import createMiddleware from 'next-intl/middleware'

import {
  defaultLocale, locales
} from './i18n/routing'

const handleI18nRouting = createMiddleware({
  locales: [...locales],
  defaultLocale,
  localePrefix: 'always',
})

const BASIC_AUTH_USER = process.env.BASIC_AUTH_USER
const BASIC_AUTH_PASSWORD = process.env.BASIC_AUTH_PASSWORD
// Доп. креды (партнёрам/CI индивидуально) — JSON-объект { "user": "password", … }.
// Личная постоянная пара BASIC_AUTH_USER/PASSWORD задаётся отдельно и всегда валидна.
const BASIC_AUTH_USERS = process.env.BASIC_AUTH_USERS

// Разбираем список доп. кредов; кривой JSON не должен ломать гейт — тогда список пуст.
function parseExtraCredentials(): Record<string, string> {
  if (!BASIC_AUTH_USERS) {
    return {}
  }

  try {
    const parsed: unknown = JSON.parse(BASIC_AUTH_USERS)

    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return {}
    }

    const result: Record<string, string> = {}
    for (const [
      user,
      password
    ] of Object.entries(parsed as Record<string, unknown>)) {
      if (user && typeof password === 'string' && password) {
        result[user] = password
      }
    }
    return result
  } catch {
    return {}
  }
}

// Карта валидных пар: личная пара имеет приоритет над одноимённой записью из списка.
const BASIC_AUTH_CREDENTIALS: Record<string, string> = {
  ...parseExtraCredentials(),
  ...(BASIC_AUTH_USER && BASIC_AUTH_PASSWORD
    ? { [BASIC_AUTH_USER]: BASIC_AUTH_PASSWORD }
    : {}),
}

function isBasicAuthEnabled() {
  return Object.keys(BASIC_AUTH_CREDENTIALS).length > 0
}

function getUnauthorizedResponse() {
  return new NextResponse('Authentication required.', {
    status: 401,
    headers: {
      'WWW-Authenticate': 'Basic realm="Expera", charset="UTF-8"'
    }
  })
}

function validateBasicAuth(request: NextRequest) {
  if (!isBasicAuthEnabled()) {
    return null
  }

  const authHeader = request.headers.get('authorization')

  if (!authHeader) {
    return getUnauthorizedResponse()
  }

  const [
    scheme,
    encoded
  ] = authHeader.split(' ')

  if (scheme !== 'Basic' || !encoded) {
    return getUnauthorizedResponse()
  }

  const decoded = atob(encoded)
  const separatorIndex = decoded.indexOf(':')

  if (separatorIndex === -1) {
    return getUnauthorizedResponse()
  }

  const username = decoded.slice(0, separatorIndex)
  const password = decoded.slice(separatorIndex + 1)

  const expectedPassword = BASIC_AUTH_CREDENTIALS[username]

  if (expectedPassword === undefined || password !== expectedPassword) {
    return getUnauthorizedResponse()
  }

  return null
}

export default function proxy(request: NextRequest) {
  if (request.method === 'OPTIONS') {
    return new NextResponse(null, {
      status: 204,
      headers: {
        Allow: 'GET, HEAD, OPTIONS',
      },
    })
  }

  const authResponse = validateBasicAuth(request)

  if (authResponse) {
    return authResponse
  }

  return handleI18nRouting(request)
}

export const config = {
  matcher: ['/((?!api|_next|_vercel|.*\\..*).*)'],
}
