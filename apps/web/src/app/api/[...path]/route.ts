import type { NextRequest } from 'next/server'

// Приоритет: API_BASE_URL → NEXT_PUBLIC_API_BASE_URL → localhost
// Должен совпадать с логикой в lib/api/api-base-url.ts
const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8000'
const RAW_API_BASE_URL =
  process.env.API_BASE_URL ??
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  DEFAULT_API_BASE_URL

function normalizeBaseUrl(baseUrl: string) {
  const trimmed = baseUrl.replace(/\/+$/u, '')
  return trimmed.endsWith('/api') ? trimmed.slice(0, -4) : trimmed
}

const API_BASE_URL = normalizeBaseUrl(RAW_API_BASE_URL)

async function proxyRequest(request: NextRequest) {
  const incomingUrl = request.nextUrl
  const incomingPath = incomingUrl.pathname

  // Django/DRF по умолчанию ожидает trailing slash и отвечает 301 на пути без него.
  // Next.js иногда нормализует pathname (без завершающего /), из-за чего клиент ловит 301.
  // Поэтому канонизируем API path здесь.
  let backendPath = incomingPath
  if (backendPath.startsWith('/api/') && !backendPath.endsWith('/')) {
    const lastSegment = backendPath.split('/').pop() ?? ''
    const looksLikeFile = lastSegment.includes('.')
    if (!looksLikeFile) {
      backendPath = `${backendPath}/`
    }
  }

  const backendUrl = new URL(`${backendPath}${incomingUrl.search}`, API_BASE_URL)

  const headers = new Headers(request.headers)
  headers.delete('host')
  headers.delete('connection')
  headers.delete('authorization')

  const method = request.method.toUpperCase()
  const hasBody = ![
    'GET',
    'HEAD'
  ].includes(method)
  const body = hasBody ? await request.arrayBuffer() : undefined

  let response: Response
  try {
    response = await fetch(backendUrl, {
      method,
      headers,
      body,
      redirect: 'manual',
    })
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Unknown proxy error'
    console.error(`[API Proxy] ${method} ${backendUrl.toString()} → ${message}`)
    return Response.json(
      { detail: `Backend unavailable: ${message}` },
      { status: 502 },
    )
  }

  const responseHeaders = new Headers(response.headers)
  responseHeaders.delete('content-encoding')
  responseHeaders.delete('content-length')

  return new Response(response.body, {
    status: response.status,
    headers: responseHeaders,
  })
}

export async function GET(request: NextRequest) {
  return proxyRequest(request)
}

export async function POST(request: NextRequest) {
  return proxyRequest(request)
}

export async function PUT(request: NextRequest) {
  return proxyRequest(request)
}

export async function PATCH(request: NextRequest) {
  return proxyRequest(request)
}

export async function DELETE(request: NextRequest) {
  return proxyRequest(request)
}

export async function HEAD(request: NextRequest) {
  return proxyRequest(request)
}

export async function OPTIONS(request: NextRequest) {
  return proxyRequest(request)
}
