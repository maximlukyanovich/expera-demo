'use client'

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
} from 'react'
import {
  useSearchParams,
} from 'next/navigation'
import {
  useLocale,
  useTranslations,
} from 'next-intl'
import { toast } from 'sonner'

import {
  searchParamsToQueryParams,
  usePathname,
  useRouter
} from '@/i18n/navigation'
import {
  SelectionBanner,
  SelectionBannerSkeleton,
} from '@/components/certificates/selection-banner'
import { useSelectionMode } from '@/components/selection-mode/selection-mode-context'
import { useCertificate } from '@/lib/api/use-certificates'

function buildHrefWithoutSelectFor(pathname: string, searchParams: URLSearchParams) {
  const params = new URLSearchParams(searchParams)
  params.delete('selectFor')

  const query = searchParamsToQueryParams(params)
  return Object.keys(query).length > 0
    ? {
      pathname,
      query,
    }
    : pathname
}

export function SelectionBannerWrapper() {
  const locale = useLocale()
  const t = useTranslations('selection.errors')
  const pathname = usePathname()
  const searchParams = useSearchParams()
  const router = useRouter()
  const { hoveredService } = useSelectionMode()
  const handledErrorRef = useRef(false)

  const selectFor = searchParams.get('selectFor')?.trim() ?? ''
  const isSelectionMode = selectFor.length > 0
  const handledVoucherRef = useRef(false)

  const certificateQuery = useCertificate(selectFor, {
    enabled: isSelectionMode,
  })

  // Voucher-mode: услуга зафиксирована при покупке, выбор недоступен. Не входим в режим выбора.
  const isVoucherCertificate = certificateQuery.data?.voucher_mode === true

  const handleExitSelection = useCallback(() => {
    const href = buildHrefWithoutSelectFor(pathname, searchParams)
    router.replace(href)
  }, [
    pathname,
    router,
    searchParams,
  ])

  useEffect(() => {
    if (!certificateQuery.isError || handledErrorRef.current) {
      return
    }

    handledErrorRef.current = true
    toast.error(t('certificateLoadTitle'), {
      description: t('certificateLoadDescription'),
    })
    handleExitSelection()
  }, [
    certificateQuery.isError,
    handleExitSelection,
    t,
  ])

  // Voucher-mode: если сертификат в режиме ваучера — выходим из режима выбора (снимаем selectFor
  // из URL). Это каскадом отключает и баннер, и select-кнопки/модалку в каталоге.
  useEffect(() => {
    if (!isVoucherCertificate || handledVoucherRef.current) {
      return
    }
    handledVoucherRef.current = true
    handleExitSelection()
  }, [
    isVoucherCertificate,
    handleExitSelection,
  ])

  const selectedServicePrice = useMemo(() => hoveredService?.price, [hoveredService])
  const selectedServiceName = useMemo(() => hoveredService?.name, [hoveredService])

  if (!isSelectionMode) {
    return null
  }

  if (certificateQuery.isLoading || !certificateQuery.data) {
    return <SelectionBannerSkeleton />
  }

  if (isVoucherCertificate) {
    return null
  }

  return (
    <SelectionBanner
      certificateBalance={parseFloat(certificateQuery.data.balance_gel)}
      selectedServicePrice={selectedServicePrice}
      selectedServiceName={selectedServiceName}
      onCancel={handleExitSelection}
      onBackToCertificate={() => {
        router.push(`/certificates/${selectFor}`, {
          locale,
        })
      }}
    />
  )
}
