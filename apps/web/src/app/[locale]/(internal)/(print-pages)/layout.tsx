import type { ReactNode } from 'react'

import { PrintBodyEffect } from '@/components/print/print-body-effect'
import { PrintToolbar } from '@/components/print/print-toolbar'

type Props = {
  children: ReactNode
}

/**
 * Layout для страниц печати: скрывает AppHeader/AppFooter и показывает тулбар.
 * Guard (только dev) применяется родительским (internal)/layout.tsx.
 */
export default function PrintPagesLayout({ children }: Props) {
  return (
    <>
      <PrintBodyEffect />
      <PrintToolbar />
      {children}
    </>
  )
}
