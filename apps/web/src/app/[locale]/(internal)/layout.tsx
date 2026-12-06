import type { ReactNode } from 'react'
import { notFound } from 'next/navigation'

import { isDemoSite } from '@/lib/demo-site'

type Props = {
  children: ReactNode
}

/**
 * Guard-layout для внутренних системных страниц.
 * Все маршруты внутри (internal) доступны только в NODE_ENV === 'development'
 * и на демо-стенде: там print-страницы (партнёрская презентация, памятка) —
 * часть показа и открываются из демо-меню.
 */
export default function InternalLayout({ children }: Props) {
  if (process.env.NODE_ENV !== 'development' && !isDemoSite) {
    notFound()
  }

  return <>{children}</>
}
