'use client'

import dynamic from 'next/dynamic'

const ThemeToggleClient = dynamic(
  () => import('@/components/theme-toggle-inner').then((m) => m.ThemeToggleInner),
  { ssr: false }
)

export function ThemeToggle() {
  return <ThemeToggleClient />
}
