'use client'
import { useMutation } from '@tanstack/react-query'
import Link from 'next/link'
import {
  useState,
} from 'react'
import { useTranslations } from 'next-intl'

import { activateCertificate } from '@/lib/api/gifts-api'
import { CopyButton } from '@/components/ui/copy-button'
import { PartnerContactsList } from '@/components/certificates/partner-contacts-list'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import type {
  CertificateResponse
} from '@/lib/api/gifts-api'
import { Button } from '@/components/ui/button'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'

type Props = {
  certificate: CertificateResponse
  publicId: string
  locale: string
}

export function CertificateActivatePanel({
  certificate,
  publicId,
  locale,
}: Props) {
  const t = useTranslations('certificate')
  const tExperience = useTranslations('experience')
  const mutation = useMutation({
    mutationFn: () => activateCertificate(publicId),
  })

  const [
    showConfirmModal,
    setShowConfirmModal
  ] = useState(false)

  const selected = certificate.selected_experience
  const gifted = certificate.gifted_experience

  const canActivate = Boolean(selected)

  const activatedExperience = mutation.data?.experience
  const activatedExperienceI18n = activatedExperience as typeof activatedExperience & {
    meeting_point_address_i18n?: Record<string, string | null>
    meeting_point_i18n?: Record<string, string | null>
    activity_area_i18n?: Record<string, string | null>
    partner?: {
      name?: string | null
      email?: string | null
      phone?: string | null
      contact_info?: string | null
      contact_info_i18n?: Record<string, string | null>
    } | null
  } | undefined
  const exactAddress = pickI18nString(
    activatedExperienceI18n?.meeting_point_address_i18n,
    locale,
    activatedExperience?.meeting_point_address ?? ''
  ).trim()
  const meetingPoint = pickI18nString(
    activatedExperienceI18n?.meeting_point_i18n,
    locale,
    activatedExperience?.meeting_point ?? ''
  ).trim()
  const activityArea = pickI18nString(
    activatedExperienceI18n?.activity_area_i18n,
    locale,
    activatedExperience?.activity_area ?? ''
  ).trim()
  const partnerContactInfo = pickI18nString(
    activatedExperienceI18n?.partner?.contact_info_i18n,
    locale,
    activatedExperienceI18n?.partner?.contact_info ?? ''
  ).trim()
  const exactLat = activatedExperience?.meeting_point_lat
  const exactLng = activatedExperience?.meeting_point_lng
  const hasMap = typeof exactLat === 'number' && typeof exactLng === 'number'
  const mapUrl = hasMap
    ? (() => {
      const delta = 0.01
      const bbox = `${exactLng - delta},${exactLat - delta},${exactLng + delta},${exactLat + delta}`
      return `https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&marker=${exactLat},${exactLng}`
    })()
    : ''

  return (
    <div className="space-y-6">
      <div className="rounded-[var(--radius-lg)] border border-border bg-card p-4 text-card-foreground shadow-[var(--elevation-1)]">
        <div className="space-y-2">
          <div className="text-sm text-muted-foreground">{t('gifted')}</div>
          {gifted ? (
            <div className="text-base font-semibold">{gifted.title}</div>
          ) : (
            <div className="text-sm text-muted-foreground">{t('notProvided')}</div>
          )}
        </div>

        <div className="mt-5 space-y-2">
          <div className="text-sm text-muted-foreground">{t('selected')}</div>
          {selected ? (
            <div className="space-y-1">
              <div className="text-base font-semibold">{selected.title}</div>
              <div className="text-sm text-muted-foreground">
                {t('price')}: {selected.price_gel} ₾
              </div>
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">{t('selectFirst')}</div>
          )}

          <div className="pt-3">
            <Button
              asChild
              variant="outline"
              size="sm"
              title={t('chooseExperience')}
            >
              <Link href={`/${locale}/catalog?selectFor=${publicId}`}>
                {t('chooseExperience')}
              </Link>
            </Button>
          </div>
        </div>

        {certificate.sender_message ? (
          <div className="mt-6 rounded-[var(--radius-md)] border border-border bg-background p-4">
            <div className="text-sm text-muted-foreground">{t('senderMessage')}</div>
            <div className="mt-1 text-sm leading-6 text-foreground">
              {certificate.sender_message}
            </div>
          </div>
        ) : null}

        <div className="mt-6">
          <Button
            type="button"
            size="default"
            className="w-full bg-brand text-brand-foreground hover:bg-brand/90"
            disabled={!canActivate || mutation.isPending}
            onClick={() => setShowConfirmModal(true)}
          >
            {mutation.isPending ? t('activating') : t('activate')}
          </Button>

          <AlertDialog open={showConfirmModal} onOpenChange={setShowConfirmModal}>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>{t('activateConfirmTitle')}</AlertDialogTitle>
                <AlertDialogDescription className="whitespace-pre-line">
                  {t('activateConfirmDescription')}
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel disabled={mutation.isPending}>
                  {t('activateConfirmCancel')}
                </AlertDialogCancel>
                <AlertDialogAction
                  disabled={!canActivate || mutation.isPending}
                  onClick={() => mutation.mutate()}
                >
                  {mutation.isPending ? t('activating') : t('activateConfirmAction')}
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>

          {mutation.data ? (
            <div className="mt-4 rounded-[var(--radius-md)] border border-border bg-background p-4">
              <div className="text-sm text-muted-foreground">
                {t('redemptionCode')}
              </div>
              <div className="mt-1 inline-flex items-center gap-2 text-base">
                <span className="font-semibold text-brand whitespace-nowrap">{mutation.data.redemption_code}</span>
                <CopyButton
                  text={mutation.data.redemption_code}
                  ariaLabel={t('redemptionCode')}
                  successMessage={tExperience('copied')}
                  errorMessage={tExperience('copyFailed')}
                />
              </div>
            </div>
          ) : null}

          {activatedExperience ? (
            <div className="mt-4 grid gap-3 rounded-[var(--radius-md)] border border-border bg-background p-4 text-sm text-muted-foreground">
              {activatedExperience.partner ? (
                <div>
                  <p className="text-sm font-medium text-foreground">{t('postActivation.partnerTitle')}</p>
                  <div className="mt-1 text-foreground">
                    <span className="text-muted-foreground">{t('postActivation.partnerNameLabel')}: </span>
                    {activatedExperience.partner.name}
                  </div>
                  <PartnerContactsList contacts={activatedExperience.partner.contacts ?? []} />
                  {partnerContactInfo && (
                    <div>
                      {t('postActivation.additionalDetailsTitle')}: {partnerContactInfo}
                    </div>
                  )}
                </div>
              ) : null}

              {exactAddress ? (
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="text-muted-foreground">{t('postActivation.addressLabel')}:</span>{' '}
                    <span className="text-foreground">{exactAddress}</span>
                  </div>
                  <CopyButton
                    text={exactAddress}
                    ariaLabel={tExperience('copyAddress')}
                    successMessage={tExperience('copied')}
                    errorMessage={tExperience('copyFailed')}
                  />
                </div>
              ) : null}
              {!exactAddress && meetingPoint ? (
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="text-muted-foreground">{tExperience('meetingPointTitle')}:</span>{' '}
                    <span className="text-foreground">{meetingPoint}</span>
                  </div>
                  <CopyButton
                    text={meetingPoint}
                    ariaLabel={tExperience('copyAddress')}
                    successMessage={tExperience('copied')}
                    errorMessage={tExperience('copyFailed')}
                  />
                </div>
              ) : null}
              {activityArea ? (
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="text-muted-foreground">{tExperience('activityAreaTitle')}:</span>{' '}
                    <span className="text-foreground">{activityArea}</span>
                  </div>
                  <CopyButton
                    text={activityArea}
                    ariaLabel={tExperience('copyAddress')}
                    successMessage={tExperience('copied')}
                    errorMessage={tExperience('copyFailed')}
                  />
                </div>
              ) : null}

              {hasMap ? (
                <div className="overflow-hidden rounded-[var(--radius-md)] border border-border bg-background">
                  <iframe
                    title={tExperience('locationMapTitle')}
                    src={mapUrl}
                    className="h-52 w-full lg:h-[300px]"
                    loading="lazy"
                    referrerPolicy="no-referrer-when-downgrade"
                  />
                  <div className="border-t border-border px-3 py-2 text-xs text-muted-foreground">
                    {tExperience('locationExactNote')}
                  </div>
                </div>
              ) : null}
            </div>
          ) : null}

          {mutation.error ? (
            <div className="mt-3 text-sm text-red-500">
              {(mutation.error as Error).message}
            </div>
          ) : null}
        </div>
      </div>

      <div className="text-xs text-muted-foreground">
        {mutation.data ? t('hintAfterActivation') : t('hintBeforeActivation')}
      </div>
    </div>
  )
}
