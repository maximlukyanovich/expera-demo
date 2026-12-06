import {
  getTranslations, setRequestLocale
} from 'next-intl/server'

import { HowExperaWorksCanvas } from '@/components/print/how-expera-works/canvas'
import type { HowExperaWorksData } from '@/components/print/how-expera-works/canvas'

type Props = {
  params: Promise<{
    locale: string
  }>
}

export default async function HowExperaWorksPage({ params }: Props) {
  const { locale } = await params
  setRequestLocale(locale)

  const t = await getTranslations('print')

  const data: HowExperaWorksData = {
    header: {
      title: t('howExperaWorks.header.title'),
      subtitle: t('howExperaWorks.header.subtitle'),
    },
    steps: [
      {
        title: t('howExperaWorks.steps.1.title'),
        description: t('howExperaWorks.steps.1.description')
      },
      {
        title: t('howExperaWorks.steps.2.title'),
        description: t('howExperaWorks.steps.2.description')
      },
      {
        title: t('howExperaWorks.steps.3.title'),
        description: t('howExperaWorks.steps.3.description')
      },
      {
        title: t('howExperaWorks.steps.4.title'),
        description: t('howExperaWorks.steps.4.description')
      },
      {
        title: t('howExperaWorks.steps.5.title'),
        description: t('howExperaWorks.steps.5.description')
      },
    ],
    highlights: {
      title: t('howExperaWorks.highlights.title'),
      cards: [
        {
          title: t('howExperaWorks.highlights.rules.title'),
          description: t('howExperaWorks.highlights.rules.description')
        },
        {
          title: t('howExperaWorks.highlights.swap.title'),
          description: t('howExperaWorks.highlights.swap.description')
        },
        {
          title: t('howExperaWorks.highlights.balance.title'),
          description: t('howExperaWorks.highlights.balance.description')
        },
        {
          title: t('howExperaWorks.highlights.model.title'),
          description: t('howExperaWorks.highlights.model.description')
        },
      ],
    },
    afterUse: {
      title: t('howExperaWorks.afterUse.title'),
      description: t('howExperaWorks.afterUse.description'),
    },
  }

  return <HowExperaWorksCanvas data={data} />
}
