export type VimeoMeta = {
  thumbnailUrl: string
  title: string
  /** Длительность в секундах */
  duration: number
  uploadDate: string
}

function extractVimeoId(embedUrl: string): string | null {
  return embedUrl.match(/vimeo\.com\/(?:video\/)?(\d+)/u)?.[1] ?? null
}

/** Конвертирует секунды в ISO 8601 duration (PT1M30S) */
export function secondsToIsoDuration(seconds: number): string {
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = seconds % 60
  let result = 'PT'
  if (h > 0) result += `${h}H`
  if (m > 0) result += `${m}M`
  if (s > 0 || (h === 0 && m === 0)) result += `${s}S`
  return result
}

export async function fetchVimeoMeta(embedUrl: string): Promise<VimeoMeta | null> {
  const id = extractVimeoId(embedUrl)
  if (!id) return null

  try {
    const res = await fetch(
      `https://vimeo.com/api/oembed.json?url=https://vimeo.com/${id}`,
      { next: { revalidate: 86400 } }
    )
    if (!res.ok) return null

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const data = await res.json() as Record<string, any>
    return {
      thumbnailUrl: String(data.thumbnail_url ?? ''),
      title: String(data.title ?? ''),
      duration: Number(data.duration ?? 0),
      uploadDate: String(data.upload_date ?? ''),
    }
  } catch {
    return null
  }
}
