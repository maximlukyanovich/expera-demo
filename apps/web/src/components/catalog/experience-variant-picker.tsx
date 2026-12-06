'use client'

import type { ReactNode } from 'react'

import { ChipGroup } from '@/components/ui/chip-group'
import {
  cn, formatPriceDisplay
} from '@/lib/utils'
import type { RenderGroup } from '@/components/catalog/use-variant-selection'

type PickerProps = {
  groups: RenderGroup[]
  onSelect: (axisId: string, value: string) => void
  size?: 'sm' | 'md'
  /** Префикс testid: модалка поверх страницы услуги иначе конфликтует. */
  testIdPrefix?: string
  className?: string
}

// Каскад разделов выбора. Состояние держит useVariantSelection — здесь только
// рендер, поэтому компонент одинаково работает во всех пяти местах.
export function ExperienceVariantPicker({
  groups,
  onSelect,
  size = 'md',
  testIdPrefix = 'variant',
  className,
}: PickerProps) {
  if (groups.length === 0) {
    return null
  }

  return (
    <div
      className={cn('flex flex-col gap-4', className)}
      data-testid={`${testIdPrefix}-picker`}
    >
      {groups.map((group) => (
        <ChipGroup
          key={group.id}
          label={group.label}
          items={group.items}
          value={group.selected}
          onChange={(value) => onSelect(group.id, value)}
          readOnly={group.readOnly}
          size={size}
          testId={`${testIdPrefix}-group-${group.slug}`}
        />
      ))}
    </div>
  )
}

type PanelProps = {
  /** «Цена» на странице услуги, название услуги — в поп-апе. */
  heading: ReactNode
  totalPrice: number | null
  /** Зачёркнутая цена до скидки, уже отформатированная. */
  strikePrice?: string | null
  /** Что показать вместо цены, пока вариант не собран. */
  fallbackPriceText?: string | null
  summary: string
  note?: string
  groups: RenderGroup[]
  onSelect: (axisId: string, value: string) => void
  testIdPrefix?: string
  /** Дополнительные строки между сводкой и примечанием (скидка, срок акции). */
  children?: ReactNode
  className?: string
}

/**
 * Блок выбора варианта: заголовок, цена, сводка и каскад разделов.
 *
 * Один компонент на страницу услуги и на поп-ап каталога — иначе две вёрстки
 * одного и того же блока разъезжаются при первой же правке. Внешнюю карточку
 * (рамку, фон, футер с кнопками) задаёт вызывающий код: у диалога и у правого
 * столбца они разные.
 */
export function ExperienceVariantPanel({
  heading,
  totalPrice,
  strikePrice = null,
  fallbackPriceText = null,
  summary,
  note,
  groups,
  onSelect,
  testIdPrefix = 'variant',
  children,
  className,
}: PanelProps) {
  const priceText = totalPrice !== null
    ? formatPriceDisplay(String(totalPrice))
    : fallbackPriceText

  return (
    <div className={className}>
      <h2 className="mb-2 text-lg font-semibold">{heading}</h2>

      <div
        className="mt-1 text-3xl font-semibold tracking-tight"
        data-testid={`${testIdPrefix}-total-price`}
      >
        {priceText === null ? (
          <span className="text-muted-foreground">—</span>
        ) : strikePrice ? (
          <div className="flex items-baseline gap-2">
            <span>{priceText} ₾</span>
            <span className="text-sm text-muted-foreground line-through">
              {strikePrice} ₾
            </span>
          </div>
        ) : (
          <span>{priceText} ₾</span>
        )}
      </div>

      {summary ? (
        <div
          className="mt-1.5 text-sm text-muted-foreground"
          data-testid={`${testIdPrefix}-summary`}
        >
          {summary}
        </div>
      ) : null}

      {children}

      {note ? (
        <div className="mt-4 text-sm text-muted-foreground">{note}</div>
      ) : null}

      <ExperienceVariantPicker
        groups={groups}
        onSelect={onSelect}
        testIdPrefix={testIdPrefix}
        className="mt-4 border-t border-border pt-4"
      />
    </div>
  )
}
