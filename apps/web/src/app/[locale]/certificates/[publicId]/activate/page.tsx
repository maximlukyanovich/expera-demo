import { getTranslations } from 'next-intl/server'

import {
  Container,
  Section
} from '@/components/layout'
import { CertificateActivatePanel } from '@/components/certificates/certificate-activate-panel'
import { getCertificate } from '@/lib/api/gifts-api'
import { isLocale } from '@/i18n/routing'

type Props = {
  params: Promise<{
    locale: string
    publicId: string
  }>
}

export default async function CertificateActivatePage({
  params,
}: Props) {
  const {
    locale,
    publicId,
  } = await params
  if (!isLocale(locale)) {
    return null
  }

  const t = await getTranslations('certificate')
  const certificate = await getCertificate(publicId)

  return (
    <Container padded>
      <Section title={t('activateTitle')} description={t('activateDescription')}>
        <CertificateActivatePanel
          certificate={certificate}
          publicId={publicId}
          locale={locale}
        />
      </Section>
    </Container>
  )
}
