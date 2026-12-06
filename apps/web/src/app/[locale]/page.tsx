import type { Metadata } from 'next'
import Link from 'next/link'
import {
  getLocale,
  getTranslations
} from 'next-intl/server'

import { EventCard } from '@/components/events'
import {
  Container,
  Section
} from '@/components/layout'
import { JsonLd } from '@/components/seo/json-ld'
import { SmoothHashLink } from '@/components/smooth-hash-link'
import { Button } from '@/components/ui/button'
import { EmbeddedVideo } from '@/components/content/embedded-video'
import { getExperiences } from '@/lib/api/gifts-api'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { experienceTitleWithCity } from '@/lib/experience/title-with-city'
import { getVideoUrl } from '@/lib/videos/get-video-url'
import {
  buildLocalizedPaths,
  buildSeoMetadata,
  getStaticSeoText
} from '@/lib/seo/metadata'
import { isLocale } from '@/i18n/routing'
import { SITE_NAME } from '@/lib/constants'
import { FeatureCard } from '@/components/marketing'

export default async function Home() {
  const locale = await getLocale()
  const t = await getTranslations('home')
  const videoUrl = getVideoUrl(locale, 'client')
  const howTrustItems = t.raw('howTrustItems') as string[]
  const benefits = t.raw('benefits.items') as Array<{
    title: string
    description: string
  }>

  const experiences = await getExperiences()
  const items = Array.isArray(experiences)
    ? experiences
    : experiences.results ?? []
  const featuredItems = items.slice(0, 3)

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'

  const organizationJsonLd = {
    '@context': 'https://schema.org',
    '@type': 'Organization',
    name: SITE_NAME,
    url: siteUrl,
    logo: `${siteUrl}/logo.png`,
  }

  return (
    <>
      <JsonLd id="organization-jsonld" data={organizationJsonLd} />
      <section className="relative overflow-hidden">
        <div className="pointer-events-none absolute inset-0">
          <div className="absolute inset-0 bg-linear-to-b from-background via-background to-background" />
          <div className="absolute inset-0 bg-[radial-gradient(80%_60%_at_50%_0%,color-mix(in_oklab,var(--brand)_30%,transparent)_0%,transparent_70%)]" />
        </div>

        <Container className="relative py-14 md:py-20">
          <div className="max-w-2xl">
            <p className="text-sm font-medium text-muted-foreground">
              {t('eyebrow')}
            </p>
            <h1 className="mt-3 text-4xl font-semibold tracking-tight md:text-5xl">
              {t('title')}
            </h1>
            <p className="mt-4 text-base leading-7 text-muted-foreground">
              {t('description')}
            </p>

            <div className="mt-8 flex flex-wrap gap-3">
              <Button
                asChild
                size="default"
                className="bg-brand text-brand-foreground hover:bg-brand/90"
              >
                <SmoothHashLink href="#featured">
                  {t('ctaPrimary')}
                </SmoothHashLink>
              </Button>
              <Button asChild variant="outline" size="default">
                <SmoothHashLink href="#video">
                  {t('ctaSecondary')}
                </SmoothHashLink>
              </Button>
            </div>
          </div>
        </Container>
      </section>

      <Section id="video" padded>
        <Container>
          <div className="max-w-2xl">
            <h2 className="text-2xl font-semibold tracking-tight md:text-3xl">
              {t('videoTitle')}
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">
              {t('videoDescription')}
            </p>
          </div>

          <div className="mt-6">
            <EmbeddedVideo
              className="max-w-140"
              src={videoUrl}
              title={t('videoTitle')}
              jsonLdId="home-video-jsonld"
            />
          </div>

          <div className="mt-6">
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              <FeatureCard
                title={t('how1.title')}
                description={t.rich('how1.description', {
                  catalogLink: (chunks) => (
                    <Link
                      href={`/${locale}/catalog`}
                      className="text-primary underline underline-offset-2"
                      prefetch
                    >
                      {chunks}
                    </Link>
                  ),
                })}
              />
              <FeatureCard
                title={t('how2.title')}
                description={t('how2.description')}
              />
              <FeatureCard
                title={t('how3.title')}
                description={t('how3.description')}
              />
              <FeatureCard
                title={t('how4.title')}
                description={t('how4.description')}
              />
              <FeatureCard
                title={t('how5.title')}
                description={t('how5.description')}
              />
              <FeatureCard
                title={t('how6.title')}
                description={t('how6.description')}
              />
            </div>
          </div>

          <div className="mt-6 grid gap-3 rounded-lg border border-border bg-card p-4 text-sm text-muted-foreground shadow-(--elevation-1) sm:grid-cols-3">
            {howTrustItems.map((item) => (
              <div key={item} className="font-medium text-foreground">
                {item}
              </div>
            ))}
          </div>
        </Container>
      </Section>

      <Section id="featured" padded>
        <Container>
          <div className="flex items-end justify-between gap-6">
            <div>
              <h2 className="text-2xl font-semibold tracking-tight md:text-3xl">
                {t('featuredTitle')}
              </h2>
              <p className="mt-2 text-sm text-muted-foreground">
                {t('featuredDescription')}
              </p>
            </div>
          </div>

          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {featuredItems.map((item) => {
              const title = experienceTitleWithCity(
                pickI18nString(item.title_i18n, locale, item.title),
                item.city_locative_i18n,
                locale
              )

              return (
                <Link
                  key={item.id}
                  href={`/${locale}/catalog/${item.slug}`}
                  prefetch
                  title={title}
                >
                  <EventCard
                    data={item}
                    locale={locale}
                  />
                </Link>
              )
            })}
          </div>

          <div className="mt-6 flex">
            <Button asChild>
              <Link href={`/${locale}/catalog`} prefetch title={t('featuredCta')}>
                {t('featuredCta')}
              </Link>
            </Button>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
            <span>{t('suggestPrompt')}</span>
            <Button
              asChild
              size="sm"
              className="bg-brand text-brand-foreground hover:bg-brand/90"
            >
              <Link href={`/${locale}/suggestions`} prefetch title={t('suggestCta')}>
                {t('suggestCta')}
              </Link>
            </Button>
          </div>
        </Container>
      </Section>

      <Section id="benefits" padded>
        <Container>
          <h2 className="text-2xl font-semibold tracking-tight md:text-3xl">
            {t('benefits.title')}
          </h2>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {benefits.map((item) => (
              <div
                key={item.title}
                className="rounded-lg border border-border bg-card p-5 shadow-(--elevation-1)"
              >
                <p className="text-sm font-semibold text-foreground">
                  {item.title}
                </p>
                <p className="mt-2 text-sm text-muted-foreground">
                  {item.description}
                </p>
              </div>
            ))}
          </div>
        </Container>
      </Section>

      <Section id="geo" padded>
        <Container>
          <h2 className="text-2xl font-semibold tracking-tight md:text-3xl">
            {t('geo.title')}
          </h2>
          <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
            {t('geo.description')}
          </p>

          <div className="mt-6 grid gap-3 rounded-lg border border-border bg-card p-5 text-sm text-muted-foreground shadow-(--elevation-1) sm:grid-cols-2">
            <div className="font-medium text-foreground">{t('geo.tbilisi')}</div>
            <div className="font-medium text-foreground">{t('geo.batumi')}</div>
            <div className="sm:col-span-2">{t('geo.note')}</div>
          </div>
        </Container>
      </Section>

      <Section id="partners" padded>
        <Container className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
          <div className="max-w-2xl">
            <h2 className="text-2xl font-semibold tracking-tight md:text-3xl">
              {t('partners.title')}
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">
              {t('partners.description')}
            </p>
          </div>
          <Button asChild size="lg">
            <Link href={`/${locale}/partners`} prefetch>
              {t('partners.cta')}
            </Link>
          </Button>
        </Container>
      </Section>

      <Section id="faq" padded>
        <Container className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
          <div>
            <h2 className="text-2xl font-semibold tracking-tight md:text-3xl">
              {t('faq.title')}
            </h2>
          </div>
          <Button asChild variant="outline" size="lg">
            <Link href={`/${locale}/faq`} prefetch>
              {t('faq.cta')}
            </Link>
          </Button>
        </Container>
      </Section>
    </>
  )
}

export async function generateMetadata(): Promise<Metadata> {
  const locale = await getLocale()

  if (!isLocale(locale)) {
    return {}
  }

  const seoText = getStaticSeoText('home', locale)
  const canonical = `/${locale}`

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths(''),
    ogImagePath: '/images/og/home.webp',
  })
}
