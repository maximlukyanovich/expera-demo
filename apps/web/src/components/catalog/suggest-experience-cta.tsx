import Link from 'next/link'
import { useTranslations } from 'next-intl'

import { Button } from '@/components/ui/button'

type Props = {
  locale: string
}

export function SuggestExperienceCta({ locale }: Props) {
  const t = useTranslations('catalog')

  return (
    <div className="flex flex-col items-center gap-3 text-center">
      <p className="text-sm text-muted-foreground">{t('suggestPrompt')}</p>
      <Button asChild size="lg" className="bg-brand text-brand-foreground hover:bg-brand/90">
        <Link href={`/${locale}/suggestions`} title={t('suggestCta')} prefetch>
          {t('suggestCta')}
        </Link>
      </Button>
    </div>
  )
}
