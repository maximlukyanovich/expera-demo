'use client'

type Props = {
  signedAt: string | null
  labels: {
    statusLabel: string
    statusValue: string
    signedAtLabel: string
    description: string
  }
}

/** Дата в формате dd.mm.yyyy HH:MM (как в сертификатах). */
function formatDate(value: string | null): string {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  const dd = String(date.getDate()).padStart(2, '0')
  const mm = String(date.getMonth() + 1).padStart(2, '0')
  const yyyy = date.getFullYear()
  const hh = String(date.getHours()).padStart(2, '0')
  const min = String(date.getMinutes()).padStart(2, '0')
  return `${dd}.${mm}.${yyyy} ${hh}:${min}`
}

export function SignedState({
  signedAt, labels
}: Props) {
  return (
    <div className="space-y-4 rounded-[var(--radius-lg)] border border-border p-6">
      <div className="flex flex-col gap-1">
        <div className="text-sm text-muted-foreground">{labels.statusLabel}</div>
        <div className="text-lg font-semibold text-emerald-600 dark:text-emerald-400">
          {labels.statusValue}
        </div>
      </div>

      {signedAt && (
        <div className="text-sm text-muted-foreground">
          {labels.signedAtLabel}: {formatDate(signedAt)}
        </div>
      )}

      <p className="text-sm text-muted-foreground">{labels.description}</p>
    </div>
  )
}
