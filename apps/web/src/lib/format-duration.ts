export function formatDuration(
  minutes: number,
  labels: { hoursShort: string; minutesShort: string }
): string {
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  if (h === 0) return `${m} ${labels.minutesShort}`
  if (m === 0) return `${h} ${labels.hoursShort}`
  return `${h} ${labels.hoursShort} ${m} ${labels.minutesShort}`
}
