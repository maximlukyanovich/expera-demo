'use client'

import { cn } from '@/lib/utils'
import { useNavigationProgress } from '@/components/providers/navigation-provider'

export function NavigationProgress() {
  const { isNavigating } = useNavigationProgress()

  return (
    <div
      className={cn(
        'pointer-events-none fixed left-0 right-0 top-0 z-60 h-0.5 bg-brand transition-opacity duration-200',
        isNavigating ? 'opacity-100' : 'opacity-0'
      )}
      aria-hidden="true"
    />
  )
}
