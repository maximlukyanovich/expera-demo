'use client'

import { useTranslations } from 'next-intl'

import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { locales } from '@/i18n/routing'
import {
  LOCALE_FLAG, LOCALE_NATIVE_LABEL
} from '@/components/locale-switcher'

type Props = {
  value: (typeof locales)[number]
  onChange: (nextLocale: (typeof locales)[number]) => void
  disabled?: boolean
}

export function LocalePicker({
  value,
  onChange,
  disabled,
}: Props) {
  const t = useTranslations('locale')
  const CurrentFlag = LOCALE_FLAG[value]
  const currentLabel = t(value)
  const tooltipText = t('switch', { current: currentLabel })

  return (
    <TooltipProvider>
      <DropdownMenu>
        <Tooltip>
          <TooltipTrigger asChild>
            <DropdownMenuTrigger asChild>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="gap-2"
                disabled={disabled}
                aria-label={tooltipText}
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
                onSelect={() => onChange(nextLocale)}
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
