import { setRequestLocale } from 'next-intl/server'

import { SITE_NAME } from '@/lib/constants'

type Props = {
  params: Promise<{
    locale: string
  }>
}

/**
 * Системная dev-страница: логотип и название бренда на весь экран
 * с фирменным градиентом. Полезна для скриншотов, демо и проверки темы.
 * URL: /{locale}/dev/brand-splash
 */
export default async function BrandSplashPage({ params }: Props) {
  const { locale } = await params
  setRequestLocale(locale)

  return (
    <div className="fixed inset-0 h-screen w-screen flex items-center justify-center overflow-hidden bg-background">
      {/* Фирменный радиальный градиент — как на главной странице */}
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute inset-0 bg-linear-to-b from-background via-background to-background" />
        <div className="absolute inset-0 bg-[radial-gradient(80%_60%_at_50%_0%,color-mix(in_oklab,var(--brand)_30%,transparent)_0%,transparent_70%)]" />
      </div>

      {/* Логотип и название — как в шапке, но на весь экран */}
      <div className="relative flex items-center gap-6">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/svg/logo.svg"
          alt={SITE_NAME}
          className="h-24 w-24 md:h-32 md:w-32"
        />
        <span className="text-6xl font-semibold tracking-tight text-foreground md:text-8xl">
          {SITE_NAME}
        </span>
      </div>
    </div>
  )
}
