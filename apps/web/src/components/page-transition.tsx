'use client'

import type { ReactNode } from 'react'
import {
  motion,
  useReducedMotion
} from 'framer-motion'
import { usePathname } from 'next/navigation'

import { cn } from '@/lib/utils'
import { MOTION } from '@/lib/motion'

type Props = {
  children: ReactNode
  className?: string
}

export function PageTransition({
  children,
  className
}: Props) {
  const pathname = usePathname()
  const prefersReducedMotion = useReducedMotion()

  const initialReduced = { opacity: 0 }
  const initialFull = {
    opacity: 0,
    y: 8,
    filter: 'blur(2px)'
  }

  const animateReduced = {
    opacity: 1,
    transition: {
      duration: MOTION.duration.micro,
      ease: MOTION.ease.outQuint
    }
  }
  const animateFull = {
    opacity: 1,
    y: 0,
    filter: 'blur(0px)',
    transition: {
      duration: MOTION.duration.page,
      ease: MOTION.ease.outQuint
    }
  }

  const initial = prefersReducedMotion ? initialReduced : initialFull
  const animate = prefersReducedMotion ? animateReduced : animateFull

  return (
    <motion.div
      key={pathname}
      className={cn('will-change-transform', className)}
      initial={initial}
      animate={animate}
    >
      {children}
    </motion.div>
  )
}
