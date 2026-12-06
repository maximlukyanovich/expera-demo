import { cn } from '@/lib/utils'
import { CroppedImage } from '@/components/ui/cropped-image'

const SIZES = {
  sm: {
    box: 'h-[72px] w-[96px]',
    sizes: '96px',
  },
  md: {
    box: 'h-[90px] w-[120px]',
    sizes: '120px',
  },
} as const

type Props = {
  src?: string | null
  alt: string
  /** Вертикальное выравнивание кадрирования, 0…100. */
  positionY?: number | null
  size?: keyof typeof SIZES
  /** `null` — не рендерить ничего, если картинки нет. */
  fallbackSrc?: string | null
  className?: string
}

/**
 * Миниатюра услуги фиксированного размера.
 *
 * Этот набор классов повторялся шестью копиями в экранах сертификата и
 * партнёра; собран в один компонент, чтобы рамка, скругление и кадрирование
 * не расходились от места к месту.
 */
export function ExperienceThumbnail({
  src,
  alt,
  positionY,
  size = 'md',
  fallbackSrc,
  className,
}: Props) {
  const preset = SIZES[size]

  return (
    <div
      className={cn(
        'relative shrink-0 overflow-hidden rounded-[var(--radius-md)]',
        preset.box,
        className
      )}
    >
      <CroppedImage
        src={src}
        alt={alt}
        positionY={positionY}
        sizes={preset.sizes}
        fallbackSrc={fallbackSrc}
      />
    </div>
  )
}
