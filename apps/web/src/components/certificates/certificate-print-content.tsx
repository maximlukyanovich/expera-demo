'use client'

import Link from 'next/link'
import { useTranslations } from 'next-intl'
import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react'
import { Printer } from 'lucide-react'

import { Button } from '@/components/ui/button'
import {
  useCertificate,
} from '@/lib/api/use-certificates'
import type { CertificateResponse } from '@/lib/api/gifts-api'
import { useExperience } from '@/lib/api/use-catalog'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { experienceTitleWithCity } from '@/lib/experience/title-with-city'
import { useVariantSnapshotParts } from '@/components/catalog/variant-snapshot-line'
import { useRouter } from '@/i18n/navigation'

import {
  CertificateCard, isSafePrintDescription
} from './certificate-card'

type Props = {
  publicId: string
  locale: string
  initialData?: CertificateResponse
}

function getRecipientName(value: CertificateResponse | undefined): string {
  if (!value) {
    return ''
  }

  return (value as Record<string, unknown>).recipient_name as string || ''
}

export function CertificatePrintContent({
  publicId,
  locale,
  initialData,
}: Props) {
  const t = useTranslations('certificate')
  const tExperience = useTranslations('experience')
  const router = useRouter()
  const [
    showCloseFallback,
    setShowCloseFallback
  ] = useState(false)
  const [
    showManualControls,
    setShowManualControls
  ] = useState(false)
  const hasPrintStartedRef = useRef(false)
  const hasCloseAttemptRef = useRef(false)
  const autoPrintTimerRef = useRef<number | null>(null)

  const certificateQuery = useCertificate(publicId, {
    initialData,
  })
  const certificate = certificateQuery.data ?? initialData
  // Строки варианта из снапшота — те же, что печатает backend-PDF.
  const variantParts = useVariantSnapshotParts(certificate?.gifted_experience_variant_snapshot)

  const giftedSlug = certificate?.gifted_experience?.slug ?? ''
  const giftedExperienceQuery = useExperience(giftedSlug, {
    enabled: Boolean(giftedSlug),
  })

  const [
    certificateUrl,
    setCertificateUrl,
  ] = useState('')

  useEffect(() => {
    setCertificateUrl(`${window.location.origin}/${locale}/certificates/${publicId}`)
  }, [
    locale,
    publicId,
  ])

  // Город в названии — как в каталоге и в PDF: одноимённые услуги в разных
  // городах иначе неотличимы в документе.
  const giftedTitle = certificate?.gifted_experience
    ? experienceTitleWithCity(
      pickI18nString(
        certificate.gifted_experience.title_i18n,
        locale,
        certificate.gifted_experience.title
      ),
      certificate.gifted_experience.city_locative_i18n,
      locale
    )
    : t('print.serviceFallback')

  const rawGiftedDescription = giftedExperienceQuery.data?.short_description
    ? pickI18nString(
      giftedExperienceQuery.data.short_description_i18n,
      locale,
      giftedExperienceQuery.data.short_description
    )
    : ''

  const giftedDescription = isSafePrintDescription(rawGiftedDescription)
    ? rawGiftedDescription
    : ''
  const recipientName = getRecipientName(certificate)

  const issuedAt =
      certificate && 'valid_from' in certificate && typeof certificate.valid_from === 'string'
        ? certificate.valid_from
        : certificate && 'issued_at' in certificate && typeof certificate.issued_at === 'string'
          ? certificate.issued_at
          : certificate && 'created_at' in certificate && typeof certificate.created_at === 'string'
            ? certificate.created_at
            : ''

  const isPrintReady = Boolean(certificate)

  const tryCloseWindow = useCallback(() => {
    if (hasCloseAttemptRef.current) {
      return
    }

    hasCloseAttemptRef.current = true
    window.close()

    window.setTimeout(() => {
      if (!window.closed) {
        setShowCloseFallback(true)
      }
    }, 350)
  }, [])

  const runPrint = useCallback(() => {
    window.print()
  }, [])

  useEffect(() => {
    document.body.dataset.printView = 'certificate'
    const previousColorScheme = document.documentElement.style.colorScheme
    const hadDarkClass = document.documentElement.classList.contains('dark')

    document.documentElement.style.colorScheme = 'light'
    document.documentElement.classList.remove('dark')

    return () => {
      delete document.body.dataset.printView
      document.documentElement.style.colorScheme = previousColorScheme
      if (hadDarkClass) {
        document.documentElement.classList.add('dark')
      }
    }
  }, [])

  useEffect(() => {
    if (!isPrintReady || hasPrintStartedRef.current) {
      return
    }

    hasPrintStartedRef.current = true

    let isDisposed = false
    const printMedia = window.matchMedia('print')

    const handleAfterPrint = () => {
      if (isDisposed) {
        return
      }

      tryCloseWindow()
    }

    const handleMediaChange = (event: MediaQueryListEvent) => {
      if (!event.matches) {
        handleAfterPrint()
      }
    }

    window.addEventListener('afterprint', handleAfterPrint)

    if (typeof printMedia.addEventListener === 'function') {
      printMedia.addEventListener('change', handleMediaChange)
    } else {
      printMedia.addListener(handleMediaChange)
    }

    const closeFallbackTimer = window.setTimeout(() => {
      if (document.visibilityState === 'visible' && document.hasFocus()) {
        tryCloseWindow()
      }
    }, 12000)

    const printFrame = window.requestAnimationFrame(() => {
      window.requestAnimationFrame(() => {
        if (!isDisposed) {
          autoPrintTimerRef.current = window.setTimeout(() => {
            runPrint()
            setShowManualControls(true)
          }, 350)
        }
      })
    })

    return () => {
      isDisposed = true
      window.removeEventListener('afterprint', handleAfterPrint)

      if (typeof printMedia.removeEventListener === 'function') {
        printMedia.removeEventListener('change', handleMediaChange)
      } else {
        printMedia.removeListener(handleMediaChange)
      }

      window.clearTimeout(closeFallbackTimer)
      if (autoPrintTimerRef.current !== null) {
        window.clearTimeout(autoPrintTimerRef.current)
        autoPrintTimerRef.current = null
      }
      window.cancelAnimationFrame(printFrame)
    }
  }, [
    isPrintReady,
    runPrint,
    tryCloseWindow,
  ])

  if (!certificate) {
    return null
  }

  const personCount = certificate.gifted_experience_person_count ?? 1
  const variantRows = [
    variantParts?.duration
      ? {
        label: tExperience('variantGroupDuration'),
        value: variantParts.duration,
      }
      : null,
    variantParts?.valueTitle
      ? {
        label: variantParts.groupLabel,
        value: variantParts.valueTitle,
      }
      : null,
  ].filter((row): row is { label: string; value: string } => row !== null)


  return (
    <div className="certificate-print-page mx-auto w-full max-w-3xl">
      <CertificateCard
        locale={locale}
        coverImageUrl={certificate.gifted_experience?.cover_image_url}
        coverPositionY={certificate.gifted_experience?.cover_image_position_y}
        experienceTitle={giftedTitle ?? ''}
        experienceDescription={giftedDescription}
        recipientName={recipientName}
        senderMessage={certificate.sender_message ?? undefined}
        amountGel={certificate.initial_amount_gel}
        personCount={personCount}
        variantRows={variantRows}
        balanceGel={certificate.balance_gel}
        issuedAt={issuedAt || undefined}
        expiresAt={certificate.expires_at ?? undefined}
        certificateUrl={certificateUrl || undefined}
        shortCode={certificate.short_code ?? undefined}
      />

      <div className="certificate-print-toolbar print:hidden mt-4 flex flex-wrap items-center justify-center gap-2 rounded-md border border-border bg-card p-4">
        <Button type="button" onClick={runPrint} className="gap-2">
          <Printer className="size-4" />
          {showManualControls ? t('print.printAgain') : t('print.action')}
        </Button>
        <Button
          type="button"
          variant="outline"
          onClick={() => router.back()}
        >
          {t('print.back')}
        </Button>
      </div>

      {showCloseFallback ? (
        <div className="certificate-print-fallback print:hidden mt-4 flex flex-wrap items-center justify-center gap-2 rounded-md border border-border bg-card p-4">
          <p className="text-sm text-muted-foreground">
            {t('print.closeFallbackHint')}
          </p>
          <Button
            type="button"
            variant="outline"
            onClick={() => router.back()}
          >
            {t('print.back')}
          </Button>
          <Button asChild>
            <Link href={`/${locale}/certificates/${publicId}`}>
              {t('print.toCertificate')}
            </Link>
          </Button>
        </div>
      ) : null}
    </div>
  )
}
