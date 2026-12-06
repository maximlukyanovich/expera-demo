import type { ImageLoaderProps } from 'next/image'

const CLOUDINARY_UPLOAD_MARKER = '/upload/'

export default function imageLoader({
  src, width, quality
}: ImageLoaderProps): string {
  // SVG не оптимизируем — /_next/image блокирует их без dangerouslyAllowSVG
  if (src.endsWith('.svg')) {
    return src
  }

  const uploadIdx = src.indexOf(CLOUDINARY_UPLOAD_MARKER)
  if (uploadIdx !== -1) {
    // Cloudinary URL — вставляем трансформации после /upload/
    const prefix = src.slice(0, uploadIdx + CLOUDINARY_UPLOAD_MARKER.length)
    const rest = src.slice(uploadIdx + CLOUDINARY_UPLOAD_MARKER.length)
    return `${prefix}f_auto,c_limit,w_${width},q_${quality ?? 75}/${rest}`
  }
  // Fallback для локальных ассетов (/logo.png, /images/...) — стандартный /_next/image
  const params = new URLSearchParams({
    url: src,
    w: String(width),
    q: String(quality ?? 75)
  })
  return `/_next/image?${params}`
}
