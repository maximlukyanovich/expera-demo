import Image from 'next/image'
import type { CSSProperties } from 'react'

import { cn } from '@/lib/utils'
import { EXPERIENCE_PLACEHOLDER_SRC } from '@/lib/images/experience-cover'
import { isLocalImageUrl } from '@/lib/images/is-local-image-url'
import { objectPositionY } from '@/lib/images/image-position'

type Props = {
  /** Сырой URL из API. Пустой — подставится `fallbackSrc`. */
  src?: string | null
  alt: string
  title?: string
  /** Вертикальное выравнивание кадрирования, 0…100. Пусто — центр. */
  positionY?: number | null
  /** Дополнительные классы на саму картинку (hover-зум, приглушение и т.п.). */
  className?: string
  sizes?: string
  priority?: boolean
  quality?: number
  /**
   * Заглушка, когда картинки нет. По умолчанию — общий плейсхолдер услуги.
   * `null` означает «не рендерить ничего»: так ведут себя экраны, где пустое
   * место лучше картинки-заглушки.
   */
  fallbackSrc?: string | null
  /** Мержится поверх `object-position` — для редких случаев вроде размытия. */
  style?: CSSProperties
}

/**
 * Кадрированная картинка услуги.
 *
 * Собирает то, что до этого повторялось в каждом месте по отдельности: фолбэк
 * на плейсхолдер, `unoptimized` для локальных файлов, `object-cover` и — новое —
 * вертикальное выравнивание кадра, заданное в админке.
 *
 * Всегда режим `fill`, поэтому **контейнер обязан быть `relative` с
 * `overflow-hidden` и задавать пропорции**: они у каждого места свои (от 210:85
 * в сертификате до 120×90 в списке активаций), и тащить их в компонент значило
 * бы описывать здесь всю витрину.
 */
export function CroppedImage({
  src,
  alt,
  title,
  positionY,
  className,
  sizes,
  priority,
  quality,
  fallbackSrc = EXPERIENCE_PLACEHOLDER_SRC,
  style,
}: Props) {
  const resolved = (src || '').trim() || fallbackSrc

  if (!resolved) {
    return null
  }

  return (
    <Image
      src={resolved}
      alt={alt}
      title={title}
      fill
      className={cn('object-cover', className)}
      sizes={sizes}
      priority={priority}
      quality={quality}
      unoptimized={isLocalImageUrl(resolved)}
      style={{
        objectPosition: objectPositionY(positionY),
        ...style,
      }}
    />
  )
}
