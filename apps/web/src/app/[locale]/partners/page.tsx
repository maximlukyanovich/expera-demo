import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'

import {
  CardsGrid, Page, Section, SectionHeading
} from '@/components/layout'
import { PageImageHeader } from '@/components/layout/page-image-header'
import { FeatureCard } from '@/components/marketing'
import {
  PartnersChecklist,
  PartnersContactsCard,
  PartnersExampleCard,
  PartnersIdeaFlow,
  PartnersSteps,
} from '@/components/partners'
import { EmbeddedVideo } from '@/components/content/embedded-video'
import { JsonLd } from '@/components/seo/json-ld'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { Button } from '@/components/ui/button'
import { Link } from '@/i18n/navigation'
import { isLocale } from '@/i18n/routing'
import {
  AUDIENCE_KEYS,
  BENEFIT_KEYS,
  CONDITION_KEYS,
  EXAMPLE_STEP_KEYS,
  HOW_IT_WORKS_STEP_KEYS,
  IDEA_STEP_KEYS,
  QUALITY_KEYS,
} from '@/lib/partners/keys'
import {
  buildLocalizedPaths,
  buildSeoMetadata,
  getStaticSeoText
} from '@/lib/seo/metadata'
import { getVideoUrl } from '@/lib/videos/get-video-url'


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

  const seoText = getStaticSeoText('partners', locale)
  const canonical = `/${locale}/partners`

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths('/partners'),
    ogImagePath: '/images/og/partners.webp',
    twitterCard: 'summary',
  })
}

export default async function PartnersPage({ params }: Props) {
  const { locale } = await params
  if (!isLocale(locale)) {
    return null
  }

  const [
    t,
    tBreadcrumbs,
    tContacts,
  ] = await Promise.all([
    getTranslations({
      locale,
      namespace: 'partners'
    }),
    getTranslations('breadcrumbs'),
    getTranslations('contacts'),
  ])

  // Контакты — из env, единый источник с `/contacts` и печатной раздаткой.
  const partnersEmail = process.env.NEXT_PUBLIC_CONTACT_PARTNERS_EMAIL ?? 'partners@expera.ge'
  const phone = process.env.NEXT_PUBLIC_CONTACT_PHONE ?? ''
  const telegramUrl = process.env.NEXT_PUBLIC_CONTACT_TELEGRAM_URL ?? ''
  const whatsappUrl = process.env.NEXT_PUBLIC_CONTACT_WHATSAPP_URL ?? ''

  const videoUrl = getVideoUrl(locale, 'partner')
  const contactFormHref = '/contacts?type=partners'

  const title = t('hero.title')
  const subtitle = t('hero.subtitle')

  const jsonLdData = {
    '@context': 'https://schema.org',
    '@type': 'WebPage',
    name: title,
    description: subtitle,
    url: `${process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'}/${locale}/partners`,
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
            { label: tBreadcrumbs('partners') },
          ]} />
          <PageImageHeader
            title={title}
            subtitle={subtitle}
            imageKey="partners"
          />
        </>
      )}
      contentClassName="space-y-10 md:space-y-14"
    >
      <JsonLd id="partners-page-jsonld" data={jsonLdData} />

      <div>
        <Button asChild size="lg" className="bg-brand text-brand-foreground hover:bg-brand/90">
          <Link href={contactFormHref} prefetch>
            {t('hero.ctaPrimary')}
          </Link>
        </Button>
      </div>

      <Section id="idea" contentClassName="space-y-6">
        <SectionHeading title={t('idea.title')} />
        <PartnersIdeaFlow
          steps={IDEA_STEP_KEYS.map((key) => t(`idea.steps.${key}`))}
        />
      </Section>

      <Section id="how-it-works" contentClassName="space-y-6">
        <SectionHeading title={t('howItWorks.title')} />

        {/* Видео показывает те же шаги, поэтому идёт перед списком и без
            собственного заголовка. Без env `getVideoUrl` вернёт пустую строку —
            тогда не показываем и подводку. `video.title` остаётся: он нужен
            iframe и разметке VideoObject, просто не выводится текстом. */}
        {videoUrl ? (
          <div className="space-y-3">
            <p className="text-sm text-muted-foreground">{t('video.description')}</p>
            <EmbeddedVideo
              className="max-w-180"
              src={videoUrl}
              title={t('video.title')}
              jsonLdId="partners-video-jsonld"
            />
          </div>
        ) : null}

        <PartnersSteps
          steps={HOW_IT_WORKS_STEP_KEYS.map((key) => t(`howItWorks.steps.${key}`))}
        />
      </Section>

      <Section id="audience" contentClassName="space-y-6">
        <SectionHeading title={t('audience.title')} />
        <CardsGrid columns={3}>
          {AUDIENCE_KEYS.map((key) => (
            <div
              key={key}
              className="rounded-md border border-border bg-card p-4 text-sm shadow-(--elevation-1)"
            >
              {t(`audience.items.${key}`)}
            </div>
          ))}
        </CardsGrid>
      </Section>

      <Section id="benefits" contentClassName="space-y-6">
        <SectionHeading title={t('benefits.title')} />
        <CardsGrid columns={2}>
          {BENEFIT_KEYS.map((key) => (
            <FeatureCard
              key={key}
              title={t(`benefits.items.${key}.title`)}
              description={t(`benefits.items.${key}.description`)}
            />
          ))}
        </CardsGrid>
      </Section>

      <Section id="terms" contentClassName="space-y-6">
        <SectionHeading title={t('conditions.title')} />
        <div className="grid gap-4 lg:grid-cols-2">
          <PartnersChecklist
            items={CONDITION_KEYS.map((key) => t(`conditions.items.${key}`))}
          />
          <PartnersExampleCard
            title={t('example.title')}
            certificate={t('example.certificate')}
            steps={EXAMPLE_STEP_KEYS.map((key) => t(`example.steps.${key}`))}
            footnote={t('example.footnote')}
          />
        </div>
      </Section>

      <Section id="quality" contentClassName="space-y-6">
        <SectionHeading title={t('quality.title')} />
        <PartnersChecklist
          description={t('quality.description')}
          items={QUALITY_KEYS.map((key) => t(`quality.items.${key}`))}
        />
      </Section>

      <Section id="start" contentClassName="space-y-6">
        <SectionHeading title={t('howToStart.title')} />
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="flex h-full flex-col items-start gap-4 rounded-lg border border-border bg-card p-5 shadow-(--elevation-1)">
            <p className="text-sm text-muted-foreground">{t('howToStart.text')}</p>
            <Button asChild className="mt-auto bg-brand text-brand-foreground hover:bg-brand/90">
              <Link href={contactFormHref} prefetch>
                {t('howToStart.cta')}
              </Link>
            </Button>
          </div>

          <PartnersContactsCard
            title={t('contacts.title')}
            emailLabel={t('contacts.emailLabel')}
            email={partnersEmail}
            phoneLabel={t('contacts.phoneLabel')}
            phone={phone}
            telegramUrl={telegramUrl}
            telegramLabel={tContacts('channels.telegram')}
            whatsappUrl={whatsappUrl}
            whatsappLabel={tContacts('channels.whatsapp')}
          />
        </div>
      </Section>
    </Page>
  )
}
