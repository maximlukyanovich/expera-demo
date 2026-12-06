import type { ReactNode } from 'react'

import { DevBodyEffect } from '@/components/print/dev-body-effect'

type Props = {
  children: ReactNode
}

/**
 * Layout для dev-страниц: скрывает AppHeader/AppFooter через data-dev-page.
 * Тулбар не отображается — страницы не предназначены для печати.
 * Guard (только dev) применяется родительским (internal)/layout.tsx.
 */
export default function DevLayout({ children }: Props) {
  return (
    <>
      <DevBodyEffect />
      {children}
    </>
  )
}
