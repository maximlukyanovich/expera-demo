import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'

type Props = {
  className?: string
}

export function EventCardSkeleton({ className }: Props) {
  return (
    <div
      className={cn(
        'flex h-full flex-col overflow-hidden rounded-[var(--radius-lg)] border border-border bg-card',
        'shadow-[var(--elevation-1)]',
        className
      )}
    >
      <Skeleton className="aspect-[16/10] w-full shrink-0 rounded-none" />
      <div className="flex flex-1 flex-col gap-3 p-4">
        <Skeleton className="h-4 w-3/4" />
        <Skeleton className="h-4 w-2/3" />
      </div>
    </div>
  )
}
