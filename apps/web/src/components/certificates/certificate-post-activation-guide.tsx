'use client'

import { useTranslations } from 'next-intl'
import {
  Info,
  ExternalLink,
} from 'lucide-react'

import { pickI18nString } from '@/lib/i18n/pick-i18n'
import type { CertificateResponse } from '@/lib/api/gifts-api'
import { PartnerContactsList } from '@/components/certificates/partner-contacts-list'
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion'
import { Button } from '@/components/ui/button'
import { CopyButton } from '@/components/ui/copy-button'
import { InfoNotice } from '@/components/ui/info-notice'
import { InfoTooltip } from '@/components/ui/info-tooltip'

type Activation = NonNullable<CertificateResponse['activations']>[number]

type Props = {
  activation: Activation
  locale: string
  voucherMode: boolean
}

// Гид «Что делать дальше» после активации: шаги, no-show и аккордеон с деталями
// для записи (код, контакты партнёра, место встречи, карта). Общий для обоих режимов:
// в voucher-mode рендерится отдельным блоком, в не-voucher — внутри блока услуги
// (историческое расположение сохранено). Подсказка про «следующую услугу» — только
// вне voucher-mode (ваучер одноразовый).
export function CertificatePostActivationGuide({
  activation, locale, voucherMode
}: Props) {
  const t = useTranslations('certificate')
  const tExperience = useTranslations('experience')

  const experience = activation.experience as typeof activation.experience & {
    meeting_point?: string | null
    meeting_point_i18n?: Record<string, string | null>
    activity_area?: string | null
    activity_area_i18n?: Record<string, string | null>
    meeting_point_address?: string | null
    meeting_point_address_i18n?: Record<string, string | null>
    meeting_point_lat?: number | null
    meeting_point_lng?: number | null
    partner?: {
      name?: string | null
      email?: string | null
      phone?: string | null
      contact_info?: string | null
      contact_info_i18n?: Record<string, string | null>
    } | null
  }

  const code = (activation as typeof activation & { redemption_code?: string }).redemption_code ?? ''
  const meetingPointAddress = pickI18nString(
    experience?.meeting_point_address_i18n,
    locale,
    experience?.meeting_point_address ?? ''
  ).trim()
  const meetingPoint = pickI18nString(
    experience?.meeting_point_i18n,
    locale,
    experience?.meeting_point ?? ''
  ).trim()
  const activityArea = pickI18nString(
    experience?.activity_area_i18n,
    locale,
    experience?.activity_area ?? ''
  ).trim()
  const partner = experience?.partner
  const partnerContactInfo = pickI18nString(
    partner?.contact_info_i18n,
    locale,
    partner?.contact_info ?? ''
  ).trim()
  // Email/phone Partner — внутренние поля платформы; клиенту показываем только
  // список `partner.contacts` и `contact_info_i18n` («Дополнительные детали»).
  const partnerContacts = partner?.contacts ?? []
  const hasContact = Boolean(
    partner?.name || partnerContacts.length || partnerContactInfo
  )
  const mapLat = experience?.meeting_point_lat
  const mapLng = experience?.meeting_point_lng
  const hasMap = typeof mapLat === 'number' && typeof mapLng === 'number'
  const hasLocation = Boolean(
    meetingPointAddress || meetingPoint || activityArea || hasMap
  )
  const meetingPlaceIsVenue = experience?.meeting_place_is_venue ?? false
  const exactAddress = pickI18nString(
    experience?.exact_address_i18n,
    locale,
    ''
  ).trim()
  const mapEmbedUrl = hasMap
    ? (() => {
      const lat = mapLat
      const lng = mapLng
      const delta = 0.05
      const bbox = `${lng - delta},${lat - delta},${lng + delta},${lat + delta}`
      return `https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&marker=${lat},${lng}`
    })()
    : ''
  const mapLink = hasMap
    ? `https://www.google.com/maps?q=${mapLat},${mapLng}`
    : null

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        {t('postActivation.intro')}
      </p>

      <ol className="space-y-1 pl-5 text-sm text-muted-foreground">
        <li className="list-decimal">{t('postActivation.step1')}</li>
        <li className="list-decimal">{t('postActivation.step2')}</li>
        <li className="list-decimal">
          {t.rich('postActivation.step3', {
            noShow: (chunks) => (
              <span className="inline-flex items-center gap-1">
                <span>{chunks}</span>
                <InfoTooltip
                  className="relative -top-0.5"
                  anchorHref="#no-show-policy"
                  ariaLabel={t('postActivation.noShowFootnoteAria')}
                />
              </span>
            ),
          })}
        </li>
      </ol>

      <div id="no-show-policy" className="scroll-mt-[calc(var(--app-header-height)+1rem)]">
        <InfoNotice
          icon={<Info className="size-4" />}
          variant="info"
        >
          {t('postActivation.noShowPolicy')}
        </InfoNotice>
      </div>

      <Accordion type="single" collapsible className="rounded-[var(--radius-md)] border border-border/70 px-4">
        <AccordionItem value="post-activation-details" className="border-none">
          <AccordionTrigger className="py-3 text-sm font-medium hover:no-underline">
            {t('postActivation.detailsTitle')}
          </AccordionTrigger>
          <AccordionContent className="space-y-4 pb-4">
            <div className="space-y-2">
              <div className="inline-flex items-center gap-2 text-sm">
                <span className="font-normal text-muted-foreground">{t('redemptionCode')}:</span>
                <span className="font-semibold text-brand whitespace-nowrap">
                  {code || '—'}
                </span>
                {code ? (
                  <CopyButton
                    text={code}
                    ariaLabel={t('redemptionCode')}
                    successMessage={tExperience('copied')}
                    errorMessage={tExperience('copyFailed')}
                  />
                ) : null}
              </div>
            </div>

            {hasContact ? (
              <div className="space-y-2">
                <p className="text-sm font-medium text-foreground">
                  {t('postActivation.partnerTitle')}{partner?.name ? `: ${partner.name}` : ''}
                </p>
                <div className="space-y-1 text-sm text-foreground">
                  <PartnerContactsList contacts={partnerContacts} className="space-y-1" />
                  {partnerContactInfo ? (
                    <p className="text-muted-foreground">
                      {t('postActivation.additionalDetailsTitle')}: {partnerContactInfo}
                    </p>
                  ) : null}
                </div>
              </div>
            ) : null}

            {hasLocation ? (
              <div className="space-y-2">
                <p className="text-sm font-medium text-foreground">
                  {t('postActivation.locationTitle')}
                </p>
                {meetingPointAddress ? (
                  <div className="flex items-center gap-2">
                    <p className="text-sm text-foreground">
                      <span className="text-muted-foreground">
                        {meetingPlaceIsVenue
                          ? t('postActivation.venueLabel')
                          : t('postActivation.meetingPointLabel')}:{' '}
                      </span>
                      {meetingPointAddress}
                    </p>
                    <CopyButton
                      text={meetingPointAddress}
                      ariaLabel={t('postActivation.meetingPointLabel')}
                      successMessage={tExperience('copied')}
                      errorMessage={tExperience('copyFailed')}
                    />
                  </div>
                ) : null}
                {!meetingPointAddress && meetingPoint ? (
                  <div className="flex items-center gap-2">
                    <p className="text-sm text-foreground">
                      <span className="text-muted-foreground">
                        {meetingPlaceIsVenue
                          ? t('postActivation.venueLabel')
                          : t('postActivation.meetingPointLabel')}:{' '}
                      </span>
                      {meetingPoint}
                    </p>
                    <CopyButton
                      text={meetingPoint}
                      ariaLabel={tExperience('copyAddress')}
                      successMessage={tExperience('copied')}
                      errorMessage={tExperience('copyFailed')}
                    />
                  </div>
                ) : null}
                {activityArea && !meetingPlaceIsVenue ? (
                  <div className="flex items-center gap-2">
                    <p className="text-sm text-foreground">
                      <span className="text-muted-foreground">{tExperience('activityAreaTitle')}:</span>{' '}
                      {activityArea}
                    </p>
                    <CopyButton
                      text={activityArea}
                      ariaLabel={tExperience('copyAddress')}
                      successMessage={tExperience('copied')}
                      errorMessage={tExperience('copyFailed')}
                    />
                  </div>
                ) : null}
                {exactAddress ? (
                  <div className="flex items-center gap-2">
                    <p className="text-sm text-foreground">
                      <span className="text-muted-foreground">{t('postActivation.addressLabel')}: </span>
                      {exactAddress}
                    </p>
                    <CopyButton
                      text={exactAddress}
                      ariaLabel={t('postActivation.addressLabel')}
                      successMessage={tExperience('copied')}
                      errorMessage={tExperience('copyFailed')}
                    />
                  </div>
                ) : null}
                {hasMap ? (
                  <div className="mt-2 overflow-hidden rounded-md border border-border bg-background">
                    <iframe
                      title={tExperience('locationMapTitle')}
                      src={mapEmbedUrl}
                      className="h-52 w-full lg:h-75"
                      loading="lazy"
                      referrerPolicy="no-referrer-when-downgrade"
                    />
                    <div className="flex items-center justify-between border-t border-border px-3 py-2 text-xs text-muted-foreground">
                      <div className="flex flex-col">
                        <span>{t('postActivation.mapPointNote')}</span>
                        <span>{tExperience('locationApproxNote')}</span>
                      </div>
                      {mapLink ? (
                        <Button
                          asChild
                          variant="link"
                          size="xs"
                          className="h-auto px-0 text-xs"
                        >
                          <a
                            href={mapLink}
                            target="_blank"
                            rel="noopener noreferrer"
                            title={t('postActivation.mapAction')}
                          >
                            {t('postActivation.mapAction')}
                            <ExternalLink className="size-3.5" />
                          </a>
                        </Button>
                      ) : null}
                    </div>
                  </div>
                ) : null}
                <InfoNotice
                  icon={<Info className="size-4" />}
                  variant="info"
                >
                  {t('postActivation.locationClarifyWithPartner')}
                </InfoNotice>
              </div>
            ) : null}
          </AccordionContent>
        </AccordionItem>
      </Accordion>

      {/* Multi-use подсказка про «следующую услугу» неприменима в voucher-mode (ваучер одноразовый). */}
      {!voucherMode ? (
        <p className="text-sm text-muted-foreground">
          {t('pendingActivationHint')}
        </p>
      ) : null}
    </div>
  )
}
