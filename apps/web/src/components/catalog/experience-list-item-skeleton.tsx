import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'

type Props = {
  className?: string
}

export function ExperienceListItemSkeleton({ className }: Props) {
  return (
    <div
      className={cn(
        'flex flex-col gap-4 overflow-hidden rounded-lg border border-border bg-card text-card-foreground shadow-(--elevation-1) md:flex-row',
        className
      )}
    >
      <Skeleton className="aspect-16/10 w-full shrink-0 rounded-none md:aspect-4/3 md:w-56" />

      <div className="flex flex-1 flex-col gap-3 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <Skeleton className="h-5 w-16 rounded-sm" />
          <Skeleton className="h-5 w-20 rounded-sm" />
          <Skeleton className="h-5 w-14 rounded-sm" />
        </div>

        <div className="space-y-2">
          <Skeleton className="h-5 w-3/5" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-5/6" />
        </div>

        <div className="grid gap-1">
          <Skeleton className="h-3 w-2/3" />
          <Skeleton className="h-3 w-3/4" />
        </div>
      </div>

      <div className="flex shrink-0 flex-col items-end justify-between gap-3 p-4 md:w-50">
        <Skeleton className="h-7 w-20" />
        <Skeleton className="h-9 w-32 rounded-md" />
      </div>
    </div>
  )
}