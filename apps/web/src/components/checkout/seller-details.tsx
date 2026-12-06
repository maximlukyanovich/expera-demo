'use client'

import { useState } from 'react'
import { ChevronDown } from 'lucide-react'
import { useTranslations } from 'next-intl'

import { CollapseSection } from '@/components/ui/collapse-section'
import { cn } from '@/lib/utils'

type Props = {
  legalName: string
  taxId: string
  legalAddress: string
}

/**
 * Блок «Данные продавца» в сводке заказа: наименование видно всегда
 * (преддоговорное раскрытие продавца при агентской модели), идентификационный
 * номер и юридический адрес — по клику, тем же паттерном, что реквизиты
 * оператора в футере. Реквизиты публичны в реестре предпринимателей;
 * операционные контакты партнёра открываются только после активации.
 */
export function CheckoutSellerDetails({
  legalName, taxId, legalAddress
}: Props) {
  const t = useTranslations('checkout')
  const [
    open,
    setOpen
  ] = useState(false)

  if (!legalName) {
    return null
  }

  const details = [
    taxId
      ? {
        label: t('seller.taxIdLabel'),
        value: taxId
      }
      : null,
    legalAddress
      ? {
        label: t('seller.legalAddressLabel'),
        value: legalAddress
      }
      : null,
  ].filter((row): row is { label: string, value: string } => row !== null)

  // Пока реквизиты не заполнены — обычная строка без раскрытия.
  if (details.length === 0) {
    return (
      <div className="flex items-center justify-between gap-3 text-muted-foreground">
        <span className="shrink-0">{t('providerLabel')}</span>
        <span className="text-right text-foreground">{legalName}</span>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-1">
      <button
        type="button"
        onClick={() => setOpen((current) => !current)}
        aria-expanded={open}
        aria-controls="checkout-seller-details"
        className="flex w-full cursor-pointer items-center justify-between gap-3 text-left text-muted-foreground transition-colors hover:text-foreground"
        data-testid="checkout-seller-toggle"
      >
        <span className="shrink-0">{t('providerLabel')}</span>
        <span className="inline-flex items-center gap-1 text-right text-foreground">
          {legalName}
          <ChevronDown
            className={cn('size-3.5 shrink-0 transition-transform duration-200', open && 'rotate-180')}
            aria-hidden="true"
          />
        </span>
      </button>

      <CollapseSection open={open}>
        <div
          id="checkout-seller-details"
          className="flex flex-col gap-1 pb-1 text-xs text-muted-foreground"
        >
          {details.map((row) => (
            <div
              key={row.label}
              className="flex flex-wrap items-start justify-between gap-x-3 gap-y-0.5"
            >
              <span>{row.label}</span>
              <span className="ml-auto min-w-0 wrap-break-word text-right">{row.value}</span>
            </div>
          ))}
        </div>
      </CollapseSection>
    </div>
  )
}
