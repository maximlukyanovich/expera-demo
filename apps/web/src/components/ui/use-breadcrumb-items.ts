'use client'

import { useTranslations } from 'next-intl'

import type { BreadcrumbItem } from './breadcrumbs'

/**
 * Хук для генерации стандартных хлебных крошек
 */
export function useBreadcrumbItems() {
  const t = useTranslations('breadcrumbs')

  const buildCatalogHref = (locale: string, selectFor?: string) => {
    if (!selectFor) {
      return `/${locale}/catalog`
    }

    return {
      pathname: `/${locale}/catalog`,
      query: {
        selectFor,
      },
    }
  }

  return {
    home: (locale: string): BreadcrumbItem => ({
      label: t('home'),
      href: `/${locale}`,
    }),
    suggestions: (locale: string): BreadcrumbItem => ({
      label: t('suggestions'),
      href: `/${locale}/suggestions`,
    }),
    catalog: (locale: string, selectFor?: string): BreadcrumbItem => ({
      label: t('catalog'),
      href: buildCatalogHref(locale, selectFor),
    }),
    certificate: (): BreadcrumbItem => ({
      label: t('certificate'),
    }),
    experience: (locale: string, slug: string, title: string): BreadcrumbItem => ({
      label: title,
      href: `/${locale}/catalog/${slug}`,
    }),
    checkout: (): BreadcrumbItem => ({
      label: t('checkout'),
    }),
  }
}
