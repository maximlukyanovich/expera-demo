import { getTranslations } from 'next-intl/server'

import { JsonLd } from '@/components/seo/json-ld'
import {
  fetchVimeoMeta, secondsToIsoDuration
} from '@/lib/videos/fetch-vimeo-meta'

import { VimeoFacade } from './vimeo-facade'

type Props = {
  className?: string
  src: string
  title: string
  /** ID для JSON-LD script-тега (должен быть уникальным на странице) */
  jsonLdId?: string
}

export async function EmbeddedVideo({
  src, title, jsonLdId, className
}: Props) {
  if (!src) return null

  const t = await getTranslations('video')
  const meta = await fetchVimeoMeta(src)

  const videoId = src.match(/vimeo\.com\/(?:video\/)?(\d+)/u)?.[1]

  const jsonLdData = meta && videoId
    ? {
      '@context': 'https://schema.org',
      '@type': 'VideoObject',
      name: meta.title || title,
      thumbnailUrl: meta.thumbnailUrl,
      uploadDate: meta.uploadDate,
      duration: secondsToIsoDuration(meta.duration),
      embedUrl: src,
      contentUrl: `https://vimeo.com/${videoId}`,
    }
    : null

  return (
    <div className={`space-y-2 ${className}`}>
      {jsonLdData && (
        <JsonLd
          id={jsonLdId ?? 'video-jsonld'}
          data={jsonLdData}
        />
      )}
      <VimeoFacade
        embedUrl={src}
        thumbnailUrl={meta?.thumbnailUrl}
        title={title}
        fallbackLabel={t('fallback')}
        ctaLabel={t('cta')}
      />
    </div>
  )
}
