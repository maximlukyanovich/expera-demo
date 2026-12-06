import Image from 'next/image'

import { SITE_NAME } from '@/lib/constants'
import { cn } from '@/lib/utils'

type Props = {
  showName?: boolean
  className?: string
  iconClassName?: string
  nameClassName?: string
}

/**
 * Логотип бренда с опциональным названием.
 */
export function BrandLogo({
  showName = true,
  className,
  iconClassName,
  nameClassName,
}: Props) {
  return (
    <div className={cn('flex items-center gap-2 whitespace-nowrap', className)}>
      <Image
        src="/logo.png"
        alt={SITE_NAME}
        title={SITE_NAME}
        width={24}
        height={24}
        className={cn('h-6 w-6', iconClassName)}
        priority
      />
      {showName && (
        <span className={cn('text-sm font-semibold tracking-tight', nameClassName)}>
          {SITE_NAME}
        </span>
      )}
    </div>
  )
}
