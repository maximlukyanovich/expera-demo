import type { ReactNode } from 'react'

import { useTapDismiss } from '@/lib/hooks/use-tap-dismiss'
import { cn } from '@/lib/utils'

type Props = {
  isOpen: boolean
  onBackdropClick: () => void
  topBar: ReactNode
  panel: ReactNode
  className?: string
}

export function StickyFiltersShell({
  isOpen,
  onBackdropClick,
  topBar,
  panel,
  className,
}: Props) {
  const backdropHandlers = useTapDismiss({
    onTap: onBackdropClick,
  })

  return (
    <div
      className={cn(
        'sticky top-[calc(var(--app-header-height)+var(--selection-banner-height,0px))] z-70 w-screen left-0 -ml-[50vw] -mr-[50vw]',
        className
      )}
      suppressHydrationWarning
    >
      <div className={cn(
        'relative z-90',
        'bg-background/90 backdrop-blur supports-backdrop-filter:bg-background/80',
        isOpen
          ? 'border-b border-transparent shadow-none'
          : 'border-b border-border/90 shadow-(--elevation-1)'
      )}>
        {topBar}
      </div>

      {isOpen ? (
        <div
          className="absolute left-0 right-0 top-full z-60 h-dvh bg-black/30"
          {...backdropHandlers}
        />
      ) : null}

      <div className={cn(
        'absolute left-0 right-0 top-full z-90 transition-all duration-200',
        isOpen
          ? 'translate-y-0 opacity-100'
          : '-translate-y-2 pointer-events-none opacity-0'
      )}
      >
        {panel}
      </div>
    </div>
  )
}
