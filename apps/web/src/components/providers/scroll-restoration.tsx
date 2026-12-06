'use client'

import { usePathname } from 'next/navigation'
import { useEffect } from 'react'

const STORAGE_KEY = 'gifts.scroll.restore.top'

export function ScrollRestoration() {
  const pathname = usePathname()

  useEffect(() => {
    const raw = window.sessionStorage.getItem(STORAGE_KEY)
    const hasHash = window.location.hash.length > 0

    if (!raw && hasHash) {
      return
    }

    let top = 0

    if (raw) {
      window.sessionStorage.removeItem(STORAGE_KEY)

      const parsed = Number(raw)
      if (!Number.isFinite(parsed) || parsed < 0) {
        return
      }

      top = parsed
    }

    requestAnimationFrame(() => {
      window.scrollTo({
        top,
        left: 0,
        behavior: 'auto',
      })
    })
  }, [pathname])

  return null
}

export function rememberScrollPositionForNextNavigation() {
  window.sessionStorage.setItem(STORAGE_KEY, String(window.scrollY))
}
