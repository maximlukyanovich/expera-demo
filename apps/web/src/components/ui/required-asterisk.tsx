type RequiredAsteriskProps = {
  className?: string
}

export function RequiredAsterisk({
  className,
}: RequiredAsteriskProps) {
  return (
    <span aria-hidden="true" className={className ?? 'ml-1 text-destructive'}>
      *
    </span>
  )
}