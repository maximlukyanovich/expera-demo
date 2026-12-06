import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip'

const FILTER_BUTTON_CLASSES = {
  active: 'inline-flex cursor-pointer items-center gap-2 rounded-md bg-brand px-3 py-1.5 text-sm font-semibold text-brand-foreground shadow-(--elevation-1) transition-all hover:bg-brand/90 hover:shadow-(--elevation-2)',
  inactive: 'inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1.5 text-sm text-foreground shadow-(--elevation-1) transition-all hover:bg-accent hover:text-accent-foreground hover:shadow-(--elevation-2)',
} as const

type FilterButtonProps = {
  onClick: () => void
  isOpen?: boolean
  isActive?: boolean
  children: React.ReactNode
  type?: 'button' | 'submit' | 'reset'
  tooltip?: string
  ariaLabel?: string
  className?: string
  activeFiltersCount?: number
}

export function FilterButton({
  onClick,
  isOpen = false,
  isActive = false,
  children,
  type = 'button',
  tooltip,
  ariaLabel,
  className,
  activeFiltersCount = 0,
}: FilterButtonProps) {
  const displayTooltip = activeFiltersCount > 0 && tooltip
    ? `${tooltip} (включены)`
    : tooltip

  // isOpen используется для кнопки раскрытия фильтров
  // isActive используется для кнопок категорий/городов/языков/людей
  const shouldHighlight = isOpen || isActive

  const button = (
    <button
      onClick={onClick}
      aria-label={ariaLabel}
      type={type}
      className={className || (shouldHighlight ? FILTER_BUTTON_CLASSES.active : FILTER_BUTTON_CLASSES.inactive)}
    >
      <span className="relative">
        {children}
        {activeFiltersCount > 0 && (
          <span className="absolute top-0 right-0 size-2.5 translate-x-[125%] -translate-y-full rounded-full bg-chart-1 shadow-sm">
            <span className="sr-only">{activeFiltersCount} активных фильтров</span>
          </span>
        )}
      </span>
    </button>
  )

  if (displayTooltip) {
    return (
      <Tooltip>
        <TooltipTrigger asChild>
          {button}
        </TooltipTrigger>
        <TooltipContent>{displayTooltip}</TooltipContent>
      </Tooltip>
    )
  }

  return button
}
