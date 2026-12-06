import { getTranslations } from 'next-intl/server'

import { EventCardSkeleton } from '@/components/events'
import {
  Container,
  Section
} from '@/components/layout'

export default async function LoadingCatalog() {
  const t = await getTranslations('catalog')

  return (
    <Container padded>
      <Section
        title={t('title')}
        description={t('loading')}
        contentClassName="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
      >
        {Array.from({ length: 3 }).map((_, idx) => (
          <EventCardSkeleton key={idx} />
        ))}
      </Section>
    </Container>
  )
}
