export type VideoType = 'client' | 'partner'

const VIDEO_ENV: Record<VideoType, Record<string, string | undefined>> = {
  client: {
    ru: process.env.NEXT_PUBLIC_VIDEO_CLIENT_RU,
    en: process.env.NEXT_PUBLIC_VIDEO_CLIENT_EN,
    ka: process.env.NEXT_PUBLIC_VIDEO_CLIENT_KA,
  },
  partner: {
    ru: process.env.NEXT_PUBLIC_VIDEO_PARTNER_RU,
    en: process.env.NEXT_PUBLIC_VIDEO_PARTNER_EN,
    ka: process.env.NEXT_PUBLIC_VIDEO_PARTNER_KA,
  },
}

export function getVideoUrl(locale: string, type: VideoType): string {
  return VIDEO_ENV[type][locale] ?? ''
}
