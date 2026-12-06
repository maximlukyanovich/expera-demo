import type { Metadata } from 'next'
import {
  Mail, Phone
} from 'lucide-react'
import { getTranslations } from 'next-intl/server'

import { Page } from '@/components/layout'
import { PageImageHeader } from '@/components/layout/page-image-header'
import {
  AppLink, neutralLinkClassName
} from '@/components/ui/app-link'
import { SocialLink } from '@/components/ui/social-link'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { JsonLd } from '@/components/seo/json-ld'
import { ContactForm } from '@/components/contacts/contact-form'
import {
  TelegramIcon, WhatsappIcon
} from '@/components/icons'
import { SmoothHashLink } from '@/components/smooth-hash-link'
import { SupportResponseNote } from '@/components/support/support-response-note'
import { isLocale } from '@/i18n/routing'
import { getOperatorInfo } from '@/lib/operator-info'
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

  const seoText = getStaticSeoText('contacts', locale)
  const canonical = `/${locale}/contacts`

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths('/contacts'),
    ogImagePath: '/images/og/contacts.webp',
    twitterCard: 'summary',
  })
}

export default async function ContactsPage({ params }: Props) {
  const { locale } = await params
  if (!isLocale(locale)) {
    return null
  }

  const [
    t,
    tFooter,
    tBreadcrumbs,
  ] = await Promise.all([
    getTranslations('contacts'),
    getTranslations('footer'),
    getTranslations('breadcrumbs'),
  ])

  const helloEmail = process.env.NEXT_PUBLIC_CONTACT_HELLO_EMAIL ?? 'hello@expera.ge'
  const supportEmail = process.env.NEXT_PUBLIC_CONTACT_SUPPORT_EMAIL ?? 'support@expera.ge'
  const partnersEmail = process.env.NEXT_PUBLIC_CONTACT_PARTNERS_EMAIL ?? 'partners@expera.ge'
  const telegramUrl = process.env.NEXT_PUBLIC_CONTACT_TELEGRAM_URL ?? ''
  const whatsappUrl = process.env.NEXT_PUBLIC_CONTACT_WHATSAPP_URL ?? ''
  const phone = process.env.NEXT_PUBLIC_CONTACT_PHONE ?? ''

  const operator = getOperatorInfo(locale)

  const hasMessengers = Boolean(telegramUrl || whatsappUrl)

  const jsonLdData = {
    '@context': 'https://schema.org',
    '@type': 'ContactPage',
    name: t('meta.title'),
    description: t('meta.description'),
    url: `${process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'}/${locale}/contacts`,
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
            { label: tBreadcrumbs('contacts') },
          ]} />
          <PageImageHeader
            title={t('title')}
            subtitle={t('description')}
            imageKey="contacts"
          />
        </>
      )}
      contentClassName="grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]"
    >
      <JsonLd id="contacts-page-jsonld" data={jsonLdData} />

      <div className="space-y-8">
        <section className="space-y-4">
          <h2 className="text-lg font-semibold text-foreground">
            {t('channels.title')}
          </h2>

          <ul className="space-y-2 text-sm">
            <li className="flex items-center gap-2">
              <Mail className="size-4 text-muted-foreground" aria-hidden="true" />
              <span className="text-muted-foreground">{t('channels.helloLabel')}:</span>
              <AppLink href={`mailto:${helloEmail}`}>{helloEmail}</AppLink>
            </li>
            <li className="flex items-center gap-2">
              <Mail className="size-4 text-muted-foreground" aria-hidden="true" />
              <span className="text-muted-foreground">{t('channels.supportLabel')}:</span>
              <AppLink href={`mailto:${supportEmail}`}>{supportEmail}</AppLink>
            </li>
            <li className="flex items-center gap-2">
              <Mail className="size-4 text-muted-foreground" aria-hidden="true" />
              <span className="text-muted-foreground">{t('channels.partnersLabel')}:</span>
              <AppLink href={`mailto:${partnersEmail}`}>{partnersEmail}</AppLink>
            </li>
            {phone ? (
              <li className="flex items-center gap-2">
                <Phone className="size-4 text-muted-foreground" aria-hidden="true" />
                <span className="text-muted-foreground">{t('channels.phoneLabel')}:</span>
                <AppLink href={`tel:${phone.replace(/\s+/g, '')}`}>{phone}</AppLink>
              </li>
            ) : null}
          </ul>

          {hasMessengers ? (
            <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm">
              {telegramUrl ? (
                <SocialLink href={telegramUrl} icon={<TelegramIcon className="size-4" />}>
                  {t('channels.telegram')}
                </SocialLink>
              ) : null}
              {whatsappUrl ? (
                <SocialLink href={whatsappUrl} icon={<WhatsappIcon className="size-4" />}>
                  {t('channels.whatsapp')}
                </SocialLink>
              ) : null}
            </div>
          ) : null}

          <p className="text-xs text-muted-foreground">
            {t.rich('channels.orFillForm', {
              link: (chunks) => (
                <SmoothHashLink href="#contact-form" focusTarget className={neutralLinkClassName}>
                  {chunks}
                </SmoothHashLink>
              ),
            })}
          </p>
          <SupportResponseNote />
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold text-foreground">
            {t('about.title')}
          </h2>
          <p className="text-sm text-muted-foreground">
            {t('about.text')}
          </p>
        </section>

        <section className="space-y-1 text-sm text-muted-foreground">
          <h2 className="text-sm font-medium text-foreground">
            {t('legal.operatorTitle')}
          </h2>
          <p>{tFooter('operatedByShort', { name: operator.name })}</p>
          {operator.address ? <p>{t('legal.operatorAddress')}: {operator.address}</p> : null}
          {operator.taxId ? <p>{t('legal.operatorTaxId')}: {operator.taxId}</p> : null}
          <p>
            <AppLink href={`mailto:${operator.email}`}>{operator.email}</AppLink>
          </p>
          {operator.cardDescriptor ? (
            <p>{t('legal.cardDescriptor', { descriptor: operator.cardDescriptor })}</p>
          ) : null}
        </section>

        <nav className="flex flex-wrap gap-x-4 gap-y-2 text-sm">
          <AppLink href="/offer">{t('legal.offer')}</AppLink>
          <AppLink href="/privacy">{t('legal.privacy')}</AppLink>
          <AppLink href="/refund">{t('legal.refund')}</AppLink>
          <AppLink href="/delivery">{t('legal.delivery')}</AppLink>
          <AppLink href="/acceptable-use">{t('legal.acceptableUse')}</AppLink>
        </nav>
      </div>

      <ContactForm locale={locale} />
    </Page>
  )
}
