'use client'

import { useTranslations } from 'next-intl'

import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { ExperienceVariantPicker } from '@/components/catalog/experience-variant-picker'
import {
  useVariantSelection,
  type VariantGroup,
  type VariantOption,
} from '@/components/catalog/use-variant-selection'

type Props = {
  isOpen: boolean
  onClose: () => void
  onConfirm: (optionId?: string) => void
  serviceName: string
  servicePrice: number
  currentBalance: number
  personCountLabel?: string
  isLoading?: boolean
  options?: VariantOption[]
  optionGroups?: VariantGroup[]
  selectedOptionId?: string | null
}

/**
 * Модальное окно подтверждения выбора услуги для сертификата
 * Показывает детали выбора: название услуги, вариант, цену, текущий и новый баланс
 */
export function ServiceSelectionConfirmModal({
  isOpen,
  onClose,
  onConfirm,
  serviceName,
  servicePrice: initialPrice,
  currentBalance,
  personCountLabel,
  isLoading = false,
  options = [],
  optionGroups = [],
  selectedOptionId: initialOptionId,
}: Props) {
  const t = useTranslations('selection.confirm')
  const tExperience = useTranslations('experience')

  // Комбинации дороже остатка сертификата выбрать нельзя.
  const variant = useVariantSelection({
    options,
    optionGroups,
    maxAffordable: currentBalance,
    initialOptionId: initialOptionId ?? null,
  })

  const servicePrice = variant.totalPrice ?? initialPrice
  const newBalance = currentBalance - servicePrice
  const isInsufficient = newBalance < 0

  const handleConfirm = () => {
    onConfirm(variant.selectedOptionId ?? undefined)
  }

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-h-[85vh] overflow-y-auto sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{t('title')}</DialogTitle>
          <DialogDescription className="sr-only">
            Confirm service selection for certificate
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Название услуги */}
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">{t('serviceName')}</p>
            <p className="font-semibold text-foreground">{serviceName}</p>
          </div>

          <ExperienceVariantPicker
            groups={variant.groups}
            onSelect={variant.select}
            testIdPrefix="confirm-variant"
          />

          {/* Вариант целиком: сюда же попадают разделы с единственным значением,
              которые пикер не выводит. */}
          {variant.summary ? (
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">
                {tExperience('variantSummaryLabel')}
              </p>
              <p
                className="font-semibold text-foreground"
                data-testid="confirm-variant-summary"
              >
                {variant.summary}
              </p>
            </div>
          ) : personCountLabel ? (
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">{t('peopleCount')}</p>
              <p className="font-semibold text-foreground">{personCountLabel}</p>
            </div>
          ) : null}

          {/* Цена услуги */}
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">{t('price')}</p>
            <p className="text-xl font-bold text-foreground">₾{servicePrice.toFixed(2)}</p>
          </div>

          <div className="border-t border-border pt-4">
            {/* Текущий баланс */}
            <div className="mb-2 flex items-center justify-between">
              <span className="text-sm text-muted-foreground">
                {t('currentBalance')}
              </span>
              <span className="font-semibold text-foreground">
                ₾{currentBalance.toFixed(2)}
              </span>
            </div>

            {/* Новый баланс */}
            <div className="flex items-center justify-between">
              <span className="text-sm text-muted-foreground">
                {t('newBalance')}
              </span>
              <span
                className={`text-lg font-bold ${
                  isInsufficient
                    ? 'text-destructive'
                    : 'text-green-600 dark:text-green-400'
                }`}
              >
                ₾{newBalance.toFixed(2)}
              </span>
            </div>
          </div>
        </div>

        <DialogFooter className="flex-col gap-2 sm:flex-row">
          <Button
            variant="outline"
            onClick={onClose}
            disabled={isLoading}
            className="w-full sm:w-auto"
          >
            {t('cancel')}
          </Button>
          <Button
            onClick={handleConfirm}
            disabled={isLoading || isInsufficient}
            className="w-full sm:w-auto"
          >
            {isLoading ? t('confirming') : t('confirm')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
