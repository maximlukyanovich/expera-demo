'use client'

declare global {
  interface Window {
    dataLayer?: Array<Record<string, unknown>>
  }
}

type Params = Record<string, unknown>

function isAnalyticsEnabled(): boolean {
  return process.env.NEXT_PUBLIC_ENABLE_ANALYTICS === 'true'
}

export function trackEvent(event: string, params?: Params) {
  if (!isAnalyticsEnabled()) return
  if (typeof window === 'undefined') return

  window.dataLayer = window.dataLayer ?? []
  window.dataLayer.push({
    event,
    ...(params ?? {}),
  })
}
