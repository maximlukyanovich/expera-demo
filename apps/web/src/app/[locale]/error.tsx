'use client'

import {
  useLocale,
  useTranslations
} from 'next-intl'
import Link from 'next/link'

import {
  Container,
  Section
} from '@/components/layout'
import { Button } from '@/components/ui/button'

type Props = {
  error: Error
  reset: () => void
}

export default function LocaleErrorPage({
  reset,
}: Props) {
  const locale = useLocale()
  const t = useTranslations('errorPage')

  return (
    <Container padded>
      <Section title={t('title')} description={t('description')}>
        <div className="flex flex-wrap gap-2">
          <Button type="button" onClick={reset}>
            {t('retry')}
          </Button>
          <Button asChild variant="outline">
            <Link href={`/${locale}`} title={t('backHome')}>{t('backHome')}</Link>
          </Button>
        </div>
      </Section>
    </Container>
  )
}
