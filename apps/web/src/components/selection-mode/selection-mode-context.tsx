'use client'

import type { ReactNode } from 'react'
import {
  createContext,
  useContext,
  useMemo,
  useState,
} from 'react'

type HoveredService = {
  name?: string
  price?: number
}

type SelectionModeContextValue = {
  hoveredService?: HoveredService
  setHoveredService: (service?: HoveredService) => void
}

const SelectionModeContext = createContext<SelectionModeContextValue | null>(null)

export function SelectionModeProvider({ children }: { children: ReactNode }) {
  const [
    hoveredService,
    setHoveredService,
  ] = useState<HoveredService | undefined>()

  const value = useMemo(
    () => ({
      hoveredService,
      setHoveredService,
    }),
    [hoveredService]
  )

  return (
    <SelectionModeContext.Provider value={value}>
      {children}
    </SelectionModeContext.Provider>
  )
}

export function useSelectionMode() {
  const context = useContext(SelectionModeContext)
  if (!context) {
    throw new Error('useSelectionMode должен использоваться внутри SelectionModeProvider')
  }

  return context
}
