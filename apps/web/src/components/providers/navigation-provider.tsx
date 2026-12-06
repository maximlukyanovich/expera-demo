'use client'

import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useTransition,
  type ReactNode,
} from 'react'

type NavigationContextValue = {
  isNavigating: boolean
  startNavigation: (navigate: () => void) => void
}

const NavigationContext = createContext<NavigationContextValue | undefined>(undefined)

type Props = {
  children: ReactNode
}

export function NavigationProvider({ children }: Props) {
  const [
    isPending,
    startTransition,
  ] = useTransition()

  const startNavigation = useCallback(
    (navigate: () => void) => {
      startTransition(() => {
        navigate()
      })
    },
    [startTransition]
  )

  const value = useMemo<NavigationContextValue>(() => ({
    isNavigating: isPending,
    startNavigation,
  }), [
    isPending,
    startNavigation,
  ])

  return (
    <NavigationContext.Provider value={value}>
      {children}
    </NavigationContext.Provider>
  )
}

export function useNavigationProgress() {
  const context = useContext(NavigationContext)
  if (!context) {
    throw new Error('useNavigationProgress must be used within NavigationProvider')
  }
  return context
}
