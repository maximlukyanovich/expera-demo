export function isLocalImageUrl(src: string | undefined | null) {
  if (!src) return false
  if (src.startsWith('/')) return false

  try {
    const url = new URL(src)
    return url.hostname === 'localhost' || url.hostname === '127.0.0.1'
  } catch {
    return false
  }
}
