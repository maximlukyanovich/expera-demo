import type { ReactNode } from 'react'

import { cn } from '@/lib/utils'

type ImageKey = 'about' | 'faq' | 'partners' | 'contacts' | 'how-it-works'

type Props = {
  title: ReactNode
  subtitle?: ReactNode
  imageKey?: ImageKey
  noImage?: boolean
  className?: string
}

const IMAGE_MAP: Record<ImageKey, string> = {
  about: '/images/og/about.webp',
  faq: '/images/og/faq.webp',
  partners: '/images/og/partners.webp',
  contacts: '/images/og/contacts.webp',
  'how-it-works': '/images/og/how-it-works.webp',
}

export function PageImageHeader({
  title,
  subtitle,
  imageKey,
  noImage = false,
  className,
}: Props) {
  const imageSrc = !noImage && imageKey ? IMAGE_MAP[imageKey] : null

  return (
    <div
      className={cn(
        'rounded-sm border border-border bg-card',
        className
      )}
    >
      {imageSrc ? (
        <div className="relative h-37.5 overflow-hidden md:h-55" style={{ willChange: 'transform' }}>
          <div
            className="absolute inset-0 bg-cover"
            style={{
              backgroundImage: `url(${imageSrc})`,
              backgroundPosition: 'center 25%',
              transform: 'translateZ(0)'
            }}
          />
          <div className="absolute inset-x-0 -bottom-3 h-28 bg-linear-to-t from-background via-background/80 to-transparent" style={{ transform: 'translateZ(0)' }} />
        </div>
      ) : null}

      <div className={cn('space-y-2 px-6 py-6 md:px-10 md:py-8')}>
        <h1 className="text-2xl font-semibold leading-8 text-foreground md:text-3xl">
          {title}
        </h1>
        {subtitle ? (
          <p className="text-sm text-muted-foreground md:text-base">
            {subtitle}
          </p>
        ) : null}
      </div>
    </div>
  )
}