import Image from 'next/image'

import { SITE_NAME } from '@/lib/constants'

type Props = {
  title: string
  subtitle: string
}

export function HowExperaWorksHeader({
  title, subtitle
}: Props) {
  return (
    <div className="flex flex-col gap-2 border-b border-[#e4e4e7] pb-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Image
            src="/logo.png"
            alt={SITE_NAME}
            width={28}
            height={28}
            className="h-7 w-7"
          />
          <span className="text-base font-semibold tracking-tight text-[#0a0a0b]">
            {SITE_NAME}
          </span>
        </div>
        <span className="text-xs text-[#71717a]">expera.ge</span>
      </div>

      <div className="mt-1">
        <h1 className="text-[22px] font-bold leading-tight text-[#0a0a0b]">
          {title}
        </h1>
        <p className="mt-1 text-sm text-[#48484e]">
          {subtitle}
        </p>
      </div>
    </div>
  )
}
