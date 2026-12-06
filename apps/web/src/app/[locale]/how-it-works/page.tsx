import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { getTranslations } from 'next-intl/server'

import { Page } from '@/components/layout'
import { PageImageHeader } from '@/components/layout/page-image-header'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { MarkdownContent } from '@/components/content/markdown-content'
import { EmbeddedVideo } from '@/components/content/embedded-video'
import { JsonLd } from '@/components/seo/json-ld'
import { isLocale } from '@/i18n/routing'
import { loadPageContent } from '@/lib/content/load-page-content'
import { getVideoUrl } from '@/lib/videos/get-video-url'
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

  const seoText = getStaticSeoText('how-it-works', locale)
  const canonical = `/${locale}/how-it-works`

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths('/how-it-works'),
    ogImagePath: '/images/og/how-it-works.webp',
    twitterCard: 'summary',
  })
}

const VIDEO_MARKER = '<!-- VIDEO_CLIENT -->'

export default async function HowItWorksPage({ params }: Props) {
  const { locale } = await params
  if (!isLocale(locale)) {
    return null
  }

  const [
    content,
    t,
    tBreadcrumbs,
  ] = await Promise.all([
    loadPageContent(locale, 'how-it-works').catch(() => null),
    getTranslations('home'),
    getTranslations('breadcrumbs'),
  ])

  if (!content) {
    notFound()
  }

  const videoUrl = getVideoUrl(locale, 'client')
  const markerIdx = content.body.indexOf(VIDEO_MARKER)
  const bodyBefore = markerIdx >= 0 ? content.body.slice(0, markerIdx).trim() : content.body
  const bodyAfter = markerIdx >= 0 ? content.body.slice(markerIdx + VIDEO_MARKER.length).trim() : ''

  const jsonLdData = {
    '@context': 'https://schema.org',
    '@type': 'WebPage',
    name: content.title,
    description: content.description,
    url: `${process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'}/${locale}/how-it-works`,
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
            { label: tBreadcrumbs('howItWorks') },
          ]} />
          <PageImageHeader
            title={content.title}
            subtitle={content.description}
            imageKey="how-it-works"
          />
        </>
      )}
      contentClassName="space-y-6"
    >
      <JsonLd id="how-it-works-page-jsonld" data={jsonLdData} />
      <MarkdownContent content={bodyBefore} />
      <EmbeddedVideo
        className="max-w-180"
        src={videoUrl}
        title={t('videoTitle')}
        jsonLdId="how-it-works-video-jsonld"
      />
      {bodyAfter && <MarkdownContent content={bodyAfter} />}
    </Page>
  )
}
