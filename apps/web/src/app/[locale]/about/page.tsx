import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { getTranslations } from 'next-intl/server'

import { Page } from '@/components/layout'
import { PageImageHeader } from '@/components/layout/page-image-header'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { JsonLd } from '@/components/seo/json-ld'
import { MarkdownContent } from '@/components/content/markdown-content'
import { loadPageContent } from '@/lib/content/load-page-content'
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

  const seoText = getStaticSeoText('about', locale)
  const canonical = `/${locale}/about`

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths('/about'),
    ogImagePath: '/images/og/about.webp',
    twitterCard: 'summary',
  })
}

export default async function AboutPage({ params }: Props) {
  const { locale } = await params
  if (!isLocale(locale)) {
    return null
  }

  const [
    content,
    tBreadcrumbs
  ] = await Promise.all([
    loadPageContent(locale, 'about').catch(() => null),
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
    url: `${process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'}/${locale}/about`,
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
            { label: tBreadcrumbs('about') },
          ]} />
          <PageImageHeader
            title={content.title}
            subtitle={content.description}
            imageKey="about"
          />
        </>
      )}
      contentClassName="space-y-6"
    >
      <JsonLd id="about-page-jsonld" data={jsonLdData} />
      <MarkdownContent content={content.body} />
    </Page>
  )
}
