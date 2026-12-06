'use client'

import {
  Moon,
  Sun
} from 'lucide-react'
import { useTranslations } from 'next-intl'
import { useTheme } from 'next-themes'

import { CycleToggle } from '@/components/ui/toggles'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger
} from '@/components/ui/tooltip'

const THEME_ITEMS = [
  {
    key: 'light' as const,
    icon: <Sun className="h-4 w-4" />
  },
  {
    key: 'dark' as const,
    icon: <Moon className="h-4 w-4" />
  },
  // Вариант "system" намеренно убран из UI (по продуктовым требованиям),
  // но оставлен в коде закомментированным для контекста.
  // {
  //   key: 'system' as const,
  //   icon: <Monitor className="h-4 w-4" />
  // }
]

export function ThemeToggleInner() {
  const t = useTranslations('theme')
  const {
    theme,
    resolvedTheme,
    setTheme
  } = useTheme()

  // next-themes по умолчанию может быть в режиме "system".
  // В UI показываем фактически применённую тему (resolvedTheme),
  // чтобы при первом заходе не отображать "system" как выбранное значение.
  const uiValue = ((theme === 'system' ? resolvedTheme : theme) ?? 'light') as (typeof THEME_ITEMS)[number]['key']
  const currentLabel = t(uiValue)
  const tooltipText = t('switch', {
    current: currentLabel
  })

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <CycleToggle
            value={uiValue}
            size="icon"
            options={THEME_ITEMS.map(({
              key,
              icon
            }) => ({
              value: key,
              label: t(key),
              icon,
              ariaLabel: t('switch', {
                current: t(key)
              })
            }))}
            onValueChange={(next) => setTheme(next)}
          />
        </TooltipTrigger>
        <TooltipContent>{tooltipText}</TooltipContent>
      </Tooltip>
    </TooltipProvider>
  )
}
