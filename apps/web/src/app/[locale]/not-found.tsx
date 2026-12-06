import Link from 'next/link'
import {
  getLocale,
  getTranslations
} from 'next-intl/server'

import {
  Container,
  Section
} from '@/components/layout'
import { Button } from '@/components/ui/button'

export default async function NotFoundPage() {
  const locale = await getLocale()
  const t = await getTranslations('notFound')

  return (
    <Container padded>
      <Section title={t('title')} description={t('description')}>
        <div className="flex flex-wrap gap-2">
          <Button asChild variant="outline">
            <Link href={`/${locale}`} title={t('backHome')}>{t('backHome')}</Link>
          </Button>
          <Button asChild>
            <Link href={`/${locale}/catalog`} title={t('backCatalog')}>{t('backCatalog')}</Link>
          </Button>
        </div>
      </Section>
    </Container>
  )
}
