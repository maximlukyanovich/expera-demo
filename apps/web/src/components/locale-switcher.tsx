'use client'

import {
  useLocale, useTranslations
} from 'next-intl'
import { useSearchParams } from 'next/navigation'
import {
  GB,
  GE,
  RU,
} from 'country-flag-icons/react/3x2'
import type { ComponentType } from 'react'

import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger
} from '@/components/ui/tooltip'
import {
  usePathname,
  useRouter,
  searchParamsToQueryParams
} from '@/i18n/navigation'
import { locales } from '@/i18n/routing'
import { rememberScrollPositionForNextNavigation } from '@/components/providers/scroll-restoration'

export const LOCALE_FLAG: Record<(typeof locales)[number], ComponentType<{ className?: string }>> = {
  ru: RU,
  en: GB,
  ka: GE,
}

export const LOCALE_NATIVE_LABEL: Record<(typeof locales)[number], string> = {
  ru: 'Русский',
  en: 'English',
  ka: 'ქართული',
}

export function LocaleSwitcher() {
  const t = useTranslations('locale')
  const locale = useLocale() as (typeof locales)[number]
  const pathname = usePathname()
  const searchParams = useSearchParams()
  const router = useRouter()
  const currentLabel = t(locale)
  const CurrentFlag = LOCALE_FLAG[locale]
  const tooltipText = t('switch', {
    current: currentLabel
  })

  const switchLocale = (nextLocale: (typeof locales)[number]) => {
    if (nextLocale === locale) {
      return
    }

    const query = searchParamsToQueryParams(searchParams)

    rememberScrollPositionForNextNavigation()
    router.replace({
      pathname,
      query,
    }, {
      locale: nextLocale,
      scroll: false,
    })
  }

  return (
    <TooltipProvider>
      <DropdownMenu>
        <Tooltip>
          <TooltipTrigger asChild>
            <DropdownMenuTrigger asChild>
              <Button
                variant="outline"
                size="sm"
                className="gap-2"
                aria-label={t('switch', {
                  current: currentLabel
                })}
              >
                <CurrentFlag className="h-3.5 w-5 rounded-xs" aria-hidden="true" />
                {currentLabel}
              </Button>
            </DropdownMenuTrigger>
          </TooltipTrigger>
          <TooltipContent>{tooltipText}</TooltipContent>
        </Tooltip>

        <DropdownMenuContent align="end">
          {locales.map((nextLocale) => {
            const Flag = LOCALE_FLAG[nextLocale]

            return (
              <DropdownMenuItem
                key={nextLocale}
                onSelect={() => switchLocale(nextLocale)}
                className="gap-2"
              >
                <Flag className="h-3.5 w-5 rounded-xs" aria-hidden="true" />
                {LOCALE_NATIVE_LABEL[nextLocale]}
              </DropdownMenuItem>
            )
          })}
        </DropdownMenuContent>
      </DropdownMenu>
    </TooltipProvider>
  )
}
