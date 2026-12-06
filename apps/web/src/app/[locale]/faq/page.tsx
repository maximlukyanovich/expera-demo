import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'

import { Page } from '@/components/layout'
import { PageImageHeader } from '@/components/layout/page-image-header'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { FAQSection } from '@/components/faq-section'
import { JsonLd } from '@/components/seo/json-ld'
import { isLocale } from '@/i18n/routing'
import {
  buildLocalizedPaths,
  buildSeoMetadata,
  getStaticSeoText
} from '@/lib/seo/metadata'

type Props = {
  params: Promise<{
    locale: string
  }>
}

// Ответы FAQ хранятся в markdown; для JSON-LD structured data кладём чистый текст
// (без ссылок/списков/жирного), иначе разметка утечёт в schema.org.
function markdownToPlainText(markdown: string): string {
  return markdown
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1') // [текст](url) → текст
    .replace(/^\s*[-*]\s+/gm, '') // маркеры списка
    .replace(/\*\*([^*]+)\*\*/g, '$1') // **жирный** → текст
    .trim()
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params
  if (!isLocale(locale)) {
    return {}
  }

  const seoText = getStaticSeoText('faq', locale)
  const canonical = `/${locale}/faq`

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths('/faq'),
    ogImagePath: '/images/og/faq.webp',
    twitterCard: 'summary',
  })
}

export default async function FAQPage({ params }: Props) {
  const { locale } = await params
  if (!isLocale(locale)) {
    return null
  }

  const [
    t,
    tBreadcrumbs
  ] = await Promise.all([
    getTranslations({
      locale,
      namespace: 'faq'
    }),
    getTranslations('breadcrumbs'),
  ])
  const title = t('title')
  const description = t('description')

  const jsonLdData = {
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: (t.raw('items') as Array<{ question: string; answer: string }>).map(
      (item) => ({
        '@type': 'Question',
        name: item.question,
        acceptedAnswer: {
          '@type': 'Answer',
          text: markdownToPlainText(item.answer),
        },
      })
    ),
  }

  return (
    <Page
      header={(
        <>
          <Breadcrumbs items={[
            {
              label: tBreadcrumbs('home'),
              href: `/${locale}`
            },
            { label: tBreadcrumbs('faq') },
          ]} />
          <PageImageHeader
            title={title}
            subtitle={description}
            imageKey="faq"
          />
        </>
      )}
      contentClassName="space-y-6"
    >
      <JsonLd id="faq-page-jsonld" data={jsonLdData} />
      <h2 className="sr-only">{title}</h2>
      <FAQSection />
    </Page>
  )
}
