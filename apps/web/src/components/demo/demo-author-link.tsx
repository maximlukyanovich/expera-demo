'use client'

import { ExternalLink } from 'lucide-react'
import { useTranslations } from 'next-intl'

import { Button } from '@/components/ui/button'
import { DEMO_AUTHOR_URL } from '@/lib/demo-site'
import { cn } from '@/lib/utils'

type Props = {
  className?: string
}

/** Ссылка на сайт разработчика (mluk.dev): там контакты для связи. */
export function DemoAuthorLink({ className }: Props) {
  const t = useTranslations('demo.author')

  return (
    <Button asChild variant="outline" size="sm" className={cn('gap-2', className)}>
      <a href={DEMO_AUTHOR_URL} target="_blank" rel="noopener noreferrer">
        {t('contact')}
        <ExternalLink aria-hidden="true" className="size-4" />
      </a>
    </Button>
  )
}
