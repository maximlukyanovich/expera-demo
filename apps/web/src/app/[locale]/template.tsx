import type { ReactNode } from 'react'

import { PageTransition } from '@/components/page-transition'

type Props = {
  children: ReactNode
}

export default function LocaleTemplate({ children }: Props) {
  return <PageTransition className="flex flex-1 flex-col">{children}</PageTransition>
}
