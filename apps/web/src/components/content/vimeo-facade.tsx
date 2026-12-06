'use client'

import Image from 'next/image'
import { useState } from 'react'
import { Play } from 'lucide-react'

import { cn } from '@/lib/utils'

type Props = {
  embedUrl: string
  thumbnailUrl?: string
  title: string
  fallbackLabel?: string
  ctaLabel?: string
  fallbackHref?: string
}

function buildIframeSrc(embedUrl: string): string {
  const url = new URL(embedUrl)
  url.searchParams.set('autoplay', '1')
  url.searchParams.set('badge', '0')
  url.searchParams.set('autopause', '0')
  url.searchParams.set('title', '0')
  url.searchParams.set('byline', '0')
  url.searchParams.set('portrait', '0')
  return url.toString()
}

export function VimeoFacade({
  embedUrl,
  thumbnailUrl,
  title,
}: Props) {
  const [
    playing,
    setPlaying
  ] = useState(false)

  return (
    <div className="w-full overflow-hidden rounded-lg border border-border bg-card shadow-(--elevation-1)">
      <div className="relative aspect-video bg-muted">
        {playing ? (
          <iframe
            src={buildIframeSrc(embedUrl)}
            title={title}
            className="absolute inset-0 h-full w-full"
            allow="autoplay; fullscreen; picture-in-picture"
            allowFullScreen
          />
        ) : (
          <button
            type="button"
            aria-label={title}
            onClick={() => setPlaying(true)}
            className="group absolute inset-0 flex h-full w-full items-center justify-center focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
          >
            {thumbnailUrl ? (
              <Image
                src={thumbnailUrl}
                alt={title}
                fill
                className={cn(
                  'object-cover transition-transform duration-300 ease-out group-hover:scale-[1.02]'
                )}
                sizes="(max-width: 768px) 100vw, (max-width: 1200px) 80vw, 800px"
                unoptimized
              />
            ) : (
              <div className="absolute inset-0 bg-muted" />
            )}
            <span className="relative z-10 flex h-16 w-16 items-center justify-center rounded-full bg-background/90 shadow-lg transition-transform duration-200 group-hover:scale-110">
              <Play className="h-7 w-7 fill-foreground text-foreground" aria-hidden="true" />
            </span>
          </button>
        )}
      </div>
    </div>
  )
}
