import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'
import { notFound } from 'next/navigation'

import { Container } from '@/components/layout'
import { ApiError } from '@/lib/api/api-error'
import { getExperience } from '@/lib/api/gifts-api'
import { isLocale } from '@/i18n/routing'
import { CheckoutContent } from '@/components/checkout/checkout-content'
import { resolveCheckoutOption } from '@/lib/checkout-url'

type Props = {
  params: Promise<{
    locale: string
  }>
  // Имя параметра третьей оси задаёт слаг раздела, поэтому ключи не перечислить.
  searchParams: Promise<Record<string, string | string[] | undefined>>
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params

  if (!isLocale(locale)) {
    return {}
  }

  const t = await getTranslations({
    locale,
    namespace: 'checkout'
  })
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'

  return {
    metadataBase: new URL(siteUrl),
    title: t('metaTitle'),
    description: t('metaDescription'),
    robots: {
      index: false,
      follow: false
    },
  }
}

export default async function CheckoutPage({
  params, searchParams
}: Props) {
  const [
    { locale },
    query
  ] = await Promise.all([
    params,
    searchParams,
  ])

  const experienceSlug = typeof query.experience === 'string' ? query.experience : undefined

  if (!isLocale(locale)) {
    return null
  }

  // Услуга обязательна
  if (!experienceSlug) {
    notFound()
  }

  const experience = await getExperience(experienceSlug).catch((error: unknown) => {
    if (error instanceof ApiError && (error.status === 404 || error.status === 400)) {
      notFound()
    }
    throw error
  })

  const selectedOption = resolveCheckoutOption(
    experience.options,
    experience.option_groups,
    query
  )

  return (
    <Container padded>
      <CheckoutContent
        locale={locale}
        experience={experience}
        selectedOption={selectedOption}
      />
    </Container>
  )
}
