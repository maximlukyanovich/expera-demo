'use client'

import type {
  ComponentPropsWithoutRef, ReactNode
} from 'react'
import ReactMarkdown from 'react-markdown'

import { cn } from '@/lib/utils'


import enMessages from '../../../../messages/en.json'
import kaMessages from '../../../../messages/ka.json'
import ruMessages from '../../../../messages/ru.json'

import type { ViewLanguage } from './language-toggle'


// Локализованные имена городов берутся из тех же `catalog.city.<slug>`
// файлов, что и остальной каталог, но индексируются здесь по языку
// договора (а не по локали сайта). Локаль сайта может быть RU, а
// партнёр в переключателе договора выбрал EN — тогда в шапке должен
// стоять «Tbilisi», а не «Тбилиси».
const cityNamesByLanguage: Record<ViewLanguage, Record<string, string>> = {
  en: (enMessages.catalog?.city as Record<string, string> | undefined) ?? {},
  ru: (ruMessages.catalog?.city as Record<string, string> | undefined) ?? {},
  ka: (kaMessages.catalog?.city as Record<string, string> | undefined) ?? {},
}

type Props = {
  content: Record<ViewLanguage, string>
  language: ViewLanguage
  /** Локализованный дисклеймер про каноничность EN — ключ по языку UI блока. */
  disclaimer: Record<ViewLanguage, string>
  /** Управляет видимостью дисклеймера (по умолчанию true). */
  showDisclaimer?: boolean
  /** Блок подписей под документом (рендерится только если передан). */
  signatureBlock?: ReactNode
  /** Slug города из `catalog.City`. Локализуется через `t('catalog.city.<slug>')`.
   * Пустая строка → шапка покажет только дату справа. */
  headerCitySlug?: string
  /** Дата подписания (или сегодня для draft). Готовая строка `dd.mm.yyyy`. */
  headerDate?: string
  className?: string
}

export function AgreementDocument({
  content,
  language,
  disclaimer,
  showDisclaimer = true,
  signatureBlock,
  headerCitySlug,
  headerDate,
  className,
}: Props) {
  const text = content[language] || content.en
  const disclaimerText = disclaimer[language] || disclaimer.en

  // Локализованное имя города по slug — паттерн каталога, но индексируем
  // не по локали сайта, а по выбранному языку договора (`language`):
  // партнёр может смотреть RU-сайт и выбрать EN-версию договора, в шапке
  // тогда должно стоять «Tbilisi». Если slug неизвестен (нет в i18n),
  // оставляем пустую строку, чтобы не показывать технический ключ.
  const slug = (headerCitySlug || '').trim()
  const cityName = slug ? cityNamesByLanguage[language]?.[slug] ?? '' : ''

  // Шапка «город — дата» рендерится сразу после `<h1>` в markdown'е.
  // Симметрично с PDF, где pdf.py делает post-processing после первого
  // `</h1>`. В наших шаблонах договора `<h1>` ровно один (заголовок
  // документа), поэтому повторного рендера здесь не будет.
  const showHeader = Boolean(cityName || headerDate)
  const renderH1 = ({
    children, ...props
  }: ComponentPropsWithoutRef<'h1'>) => (
    <>
      <h1 {...props}>{children}</h1>
      {showHeader && (
        <div className="agreement-header mt-2 mb-5 flex items-baseline justify-between gap-4 text-[0.9375rem]">
          <span>{cityName}</span>
          <span>{headerDate ?? ''}</span>
        </div>
      )}
    </>
  )

  return (
    <div
      className={cn(
        'agreement-light rounded-[var(--radius-lg)] border border-[#e4e4e7] p-6 md:p-10 shadow-sm',
        className
      )}
    >
      {showDisclaimer && (
        <div className="mb-4 rounded-[var(--radius-sm)] border border-[#fde68a] bg-[#fffbeb] px-4 py-3 text-sm text-[#92400e]">
          {disclaimerText}
        </div>
      )}
      <div className="prose-sm max-w-none">
        <ReactMarkdown components={{ h1: renderH1 }}>{text}</ReactMarkdown>
      </div>
      {signatureBlock}
    </div>
  )
}
