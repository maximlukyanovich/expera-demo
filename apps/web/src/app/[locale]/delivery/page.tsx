import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { getTranslations } from 'next-intl/server'

import { Page } from '@/components/layout'
import { PageHeader } from '@/components/layout/page-header'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { JsonLd } from '@/components/seo/json-ld'
import { MarkdownContent } from '@/components/content/markdown-content'
import { loadPageContent } from '@/lib/content/load-page-content'
import {
  buildOperatorReplacements, getOperatorInfo
} from '@/lib/operator-info'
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

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params
  if (!isLocale(locale)) {
    return {}
  }

  const seoText = getStaticSeoText('delivery', locale)
  const canonical = `/${locale}/delivery`

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths('/delivery'),
    ogImagePath: '/images/og/delivery.webp',
    twitterCard: 'summary',
  })
}

export default async function DeliveryPage({ params }: Props) {
  const { locale } = await params
  if (!isLocale(locale)) {
    return null
  }

  const operator = getOperatorInfo(locale)
  const [
    content,
    tBreadcrumbs
  ] = await Promise.all([
    loadPageContent(locale, 'delivery', buildOperatorReplacements(operator)).catch(() => null),
    getTranslations('breadcrumbs'),
  ])

  if (!content) {
    notFound()
  }

  const jsonLdData = {
    '@context': 'https://schema.org',
    '@type': 'WebPage',
    name: content.title,
    description: content.description,
    url: `${process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'}/${locale}/delivery`,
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
            { label: tBreadcrumbs('delivery') },
          ]} />
          <PageHeader title={content.title} description={content.description} />
        </>
      )}
      contentClassName="space-y-6"
    >
      <JsonLd id="delivery-page-jsonld" data={jsonLdData} />
      <MarkdownContent content={content.body} />
    </Page>
  )
}
