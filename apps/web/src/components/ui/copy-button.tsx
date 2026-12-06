'use client'

import { Copy } from 'lucide-react'
import { toast } from 'sonner'

import { cn } from '@/lib/utils'
import { IconActionButton } from '@/components/ui/icon-action-button'

type Props = {
  text: string
  ariaLabel: string
  successMessage: string
  errorMessage: string
  className?: string
}

export function CopyButton({
  text,
  ariaLabel,
  successMessage,
  errorMessage,
  className,
}: Props) {
  const handleCopy = async () => {
    try {
      if (!navigator?.clipboard?.writeText) {
        throw new Error('Clipboard API is not available')
      }

      await navigator.clipboard.writeText(text)
      toast.success(successMessage)
    } catch {
      toast.error(errorMessage)
    }
  }

  return (
    <IconActionButton
      icon={<Copy />}
      label={ariaLabel}
      onClick={handleCopy}
      withCheck={false}
      className={cn('h-7 w-7', className)}
    />
  )
}
