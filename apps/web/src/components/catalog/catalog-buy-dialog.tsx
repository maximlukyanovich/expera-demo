'use client'

import { useTranslations } from 'next-intl'

import { trackEvent } from '@/components/analytics/track-event'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { AppLink } from '@/components/ui/app-link'
import { ExperienceVariantPanel } from '@/components/catalog/experience-variant-picker'
import { useVariantSelection } from '@/components/catalog/use-variant-selection'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { formatPriceDisplay } from '@/lib/utils'
import { buildCheckoutParams } from '@/lib/checkout-url'
import {
  searchParamsToQueryParams,
  useRouter,
} from '@/i18n/navigation'
import type { ExperienceListResponse } from '@/lib/api/gifts-api'

type ExperienceItem = ExperienceListResponse['results'][number]

type CatalogBuyDialogProps = {
  item: ExperienceItem
  locale: string
  onClose: () => void
}

export function CatalogBuyDialog({
  item,
  locale,
  onClose,
}: CatalogBuyDialogProps) {
  const t = useTranslations('catalog')
  const tExperience = useTranslations('experience')
  const tSelectionConfirm = useTranslations('selection.confirm')
  const router = useRouter()

  const variant = useVariantSelection({
    options: item.options,
    optionGroups: item.option_groups,
  })

  const title = pickI18nString(item.title_i18n, locale, item.title)

  const handleConfirm = () => {
    const selected = variant.selectedOption
    if (!selected) return

    trackEvent('begin_checkout', {
      source: 'catalog_dialog',
      experience_slug: item.slug,
      experience_option_id: variant.selectedOptionId,
      person_count: selected.person_count,
      duration_minutes: selected.duration_minutes ?? null,
      variant_value: selected.group_value_id ?? null,
      currency: 'GEL',
      value: variant.totalPrice ?? undefined,
      items: [
        {
          item_id: item.slug,
          item_name: title,
          price: variant.totalPrice ?? undefined,
          person_count: selected.person_count,
        },
      ],
    })

    const params = new URLSearchParams(
      buildCheckoutParams(item.slug, selected, item.option_groups)
    )
    onClose()
    router.push({
      pathname: '/checkout',
      query: searchParamsToQueryParams(params),
    }, {
      locale,
    })
  }

  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent className="max-h-[85vh] overflow-y-auto sm:max-w-md">
        <DialogHeader className="sr-only">
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{tExperience('selectPeopleCount')}</DialogDescription>
        </DialogHeader>

        {/* Тот же блок, что в правом столбце страницы услуги: заголовком здесь
            выступает название услуги, а не слово «Цена». */}
        <ExperienceVariantPanel
          heading={title}
          totalPrice={variant.totalPrice}
          strikePrice={variant.originalPrice !== null
            ? formatPriceDisplay(String(variant.originalPrice))
            : null}
          summary={variant.summary}
          groups={variant.groups}
          onSelect={variant.select}
          testIdPrefix="dialog-variant"
        >
          {/* Из поп-апа надо иметь возможность уйти на полное описание услуги:
              в каталоге его не видно, а решение о покупке принимается здесь. */}
          <AppLink
            href={`/catalog/${item.slug}`}
            variant="brand"
            className="mt-2 inline-block text-sm font-medium"
            title={tExperience('servicePage')}
          >
            {tExperience('servicePage')}
          </AppLink>
        </ExperienceVariantPanel>

        <DialogFooter className="flex-col gap-2 sm:flex-row">
          <Button
            variant="outline"
            onClick={onClose}
            className="w-full sm:w-auto"
          >
            {tSelectionConfirm('cancel')}
          </Button>
          <Button
            className="w-full sm:w-auto"
            disabled={!variant.isComplete}
            onClick={handleConfirm}
          >
            {t('buyAsGift')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
