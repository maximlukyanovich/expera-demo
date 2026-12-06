'use client'

import { Button } from '@/components/ui/button'

export type ViewLanguage = 'en' | 'ru' | 'ka'

type Props = {
  value: ViewLanguage
  onChange: (value: ViewLanguage) => void
  labels: Record<ViewLanguage, string>
  ariaLabel?: string
}

const ORDER: ViewLanguage[] = [
  'en',
  'ru',
  'ka'
]

export function LanguageToggle({
  value, onChange, labels, ariaLabel
}: Props) {
  return (
    <div
      role="group"
      aria-label={ariaLabel}
      className="inline-flex overflow-hidden rounded-[var(--radius-sm)] border border-border"
    >
      {ORDER.map((language) => (
        <Button
          key={language}
          type="button"
          variant={value === language ? 'default' : 'ghost'}
          size="sm"
          className="cursor-pointer rounded-none"
          onClick={() => onChange(language)}
          aria-pressed={value === language}
        >
          {labels[language]}
        </Button>
      ))}
    </div>
  )
}
