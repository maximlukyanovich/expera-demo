import type { AriaAttributes } from 'react'

/**
 * Базовые пропсы для всех SVG-иконок проекта.
 * Размер задаётся числом или строкой (для случаев вроде "1em"), применяется к width/height SVG.
 * Дополнительную стилизацию (в т.ч. цвет через currentColor) удобно навешивать через className.
 */
export type IconBaseProps = {
  size?: number | string
  className?: string
  title?: string
} & Pick<AriaAttributes, 'aria-label' | 'aria-hidden' | 'aria-labelledby'>

/**
 * Пропсы для обычных (нефирменных) иконок: добавляют возможность переопределить цвет.
 * По умолчанию иконки используют `currentColor`, поэтому color нужен редко —
 * предпочтительный путь управления цветом через Tailwind-класс `text-*`.
 */
export type IconProps = IconBaseProps & {
  color?: string
}
