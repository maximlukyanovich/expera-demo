import type { ReactNode } from 'react'

import { cn } from '@/lib/utils'
import { Container } from '@/components/layout/container'
import { PageHeader } from '@/components/layout/page-header'

type PageAlign = 'start' | 'center'

type Props = {
  children?: ReactNode
  title?: ReactNode
  description?: ReactNode
  actions?: ReactNode
  header?: ReactNode
  className?: string
  containerClassName?: string
  headerClassName?: string
  contentClassName?: string
  align?: PageAlign
  size?: Parameters<typeof Container>[0]['size']
}

export function Page({
  children,
  title,
  description,
  actions,
  header,
  className,
  containerClassName,
  headerClassName,
  contentClassName,
  align = 'start',
  size = 'md'
}: Props) {
  const isCentered = align === 'center'

  const resolvedHeader =
    header ??
    (title ? (
      <PageHeader
        title={title}
        description={description}
        actions={actions}
        className={headerClassName}
      />
    ) : null)

  return (
    <div
      className={cn(
        'flex w-full flex-1 flex-col py-10 md:py-14',
        isCentered && 'justify-center',
        className
      )}
    >
      <Container size={size} className={cn(containerClassName)}>
        <div className="flex flex-col gap-8">
          {resolvedHeader ? (
            <div className={cn(title ? undefined : headerClassName)}>
              {resolvedHeader}
            </div>
          ) : null}

          {children ? <div className={cn(contentClassName)}>{children}</div> : null}
        </div>
      </Container>
    </div>
  )
}
