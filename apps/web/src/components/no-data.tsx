import Link from 'next/link'
import { SearchX } from 'lucide-react'

import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle
} from '@/components/ui/cards'

type Props = {
  title: string
  description?: string
  actionLabel?: string
  actionHref?: string
  secondaryActionLabel?: string
  secondaryActionHref?: string
  secondaryActionClassName?: string
}

export function NoData({
  title,
  description,
  actionLabel,
  actionHref,
  secondaryActionLabel,
  secondaryActionHref,
  secondaryActionClassName,
}: Props) {
  return (
    <Card className="mx-auto max-w-xl">
      <CardHeader className="items-center text-center">
        <div className="flex size-10 items-center justify-center rounded-full border border-border bg-background text-muted-foreground">
          <SearchX className="size-5" />
        </div>
        <CardTitle className="mt-2">{title}</CardTitle>
        {description ? <CardDescription>{description}</CardDescription> : null}
      </CardHeader>

      {(actionHref && actionLabel) || (secondaryActionHref && secondaryActionLabel) ? (
        <CardContent className="flex flex-wrap justify-center gap-3">
          {actionHref && actionLabel ? (
            <Button asChild variant="outline">
              <Link href={actionHref} title={actionLabel}>{actionLabel}</Link>
            </Button>
          ) : null}
          {secondaryActionHref && secondaryActionLabel ? (
            <Button asChild variant="ghost" className={secondaryActionClassName}>
              <Link href={secondaryActionHref} title={secondaryActionLabel}>{secondaryActionLabel}</Link>
            </Button>
          ) : null}
        </CardContent>
      ) : null}
    </Card>
  )
}
