import {
  getTranslations, setRequestLocale
} from 'next-intl/server'

import { PartnerPitchCanvas } from '@/components/print/partner-pitch/canvas'
import type { PartnerPitchData } from '@/components/print/partner-pitch/canvas'
import {
  BENEFIT_KEYS,
  PITCH_CONDITION_KEYS,
  EXAMPLE_STEP_KEYS,
  HOW_IT_WORKS_STEP_KEYS,
  IDEA_STEP_KEYS,
} from '@/lib/partners/keys'

type Props = {
  params: Promise<{
    locale: string
  }>
}

export default async function PartnerPitchPage({ params }: Props) {
  const { locale } = await params
  setRequestLocale(locale)

  // Тот же namespace, что и у публичной `/partners`: раздатка и сайт должны
  // рассказывать одно и то же. Печатное-специфичное живёт в `partners.pitch.*`.
  const t = await getTranslations('partners')

  // Контакты — из env, как на сайте: раньше они были захардкожены в переводах
  // и разошлись с публичными (admin@ вместо partners@, старый номер).
  const partnersEmail = process.env.NEXT_PUBLIC_CONTACT_PARTNERS_EMAIL ?? 'partners@expera.ge'
  const phone = process.env.NEXT_PUBLIC_CONTACT_PHONE ?? ''

  const data: PartnerPitchData = {
    header: {
      title: t('pitch.headerTitle'),
    },
    idea: {
      title: t('idea.title'),
      steps: IDEA_STEP_KEYS.map((key) => t(`idea.steps.${key}`)),
    },
    howItWorks: {
      title: t('howItWorks.title'),
      steps: HOW_IT_WORKS_STEP_KEYS.map((key) => t(`howItWorks.steps.${key}`)),
    },
    benefits: {
      title: t('benefits.title'),
      items: BENEFIT_KEYS.map((key) => ({
        title: t(`benefits.items.${key}.title`),
        description: t(`benefits.items.${key}.description`),
      })),
    },
    conditions: {
      title: t('conditions.title'),
      items: PITCH_CONDITION_KEYS.map((key) => t(`conditions.items.${key}`)),
    },
    example: {
      title: t('example.title'),
      certificate: t('example.certificate'),
      steps: EXAMPLE_STEP_KEYS.map((key) => t(`example.steps.${key}`)),
      footnote: t('example.footnote'),
    },
    howToStart: {
      title: t('howToStart.title'),
      text: t('howToStart.text'),
    },
    contacts: {
      title: t('contacts.title'),
      email: partnersEmail,
      phone,
      phoneNote: t('contacts.phoneNote'),
    },
  }

  return <PartnerPitchCanvas data={data} />
}
