import { redirect } from 'next/navigation'

import { defaultLocale } from '@/i18n/routing'

type Props = {
  params: Promise<{
    slug?: string[]
  }>
}

export default async function CatalogRedirectPage({ params }: Props) {
  const { slug } = await params
  const suffix = slug?.join('/') ?? ''
  const target = suffix ? `/${defaultLocale}/catalog/${suffix}` : `/${defaultLocale}/catalog`

  redirect(target)
}
