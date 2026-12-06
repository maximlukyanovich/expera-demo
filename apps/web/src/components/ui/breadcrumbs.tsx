import type { ComponentProps } from 'react'
import Link from 'next/link'
import { ChevronRight } from 'lucide-react'

type LinkHref = ComponentProps<typeof Link>['href']

export type BreadcrumbItem = {
  label: string
  href?: LinkHref
}

type Props = {
  items: BreadcrumbItem[]
  className?: string
}

/**
 * Компонент хлебных крошек для навигации
 * Автоматически добавляет разделители между элементами
 *
 * Крошки выложены строчным потоком (`inline`), а не флексом: при флексе длинное
 * название переносится внутри своего пункта, а стрелка-разделитель остаётся
 * отдельным flex-элементом и повисает справа по центру двух строк. В строчном
 * потоке разделитель ведёт себя как обычный символ и переносится вместе с текстом.
 */
export function Breadcrumbs({
  items, className = ''
}: Props) {
  if (items.length === 0) return null

  return (
    <nav
      aria-label="Breadcrumb"
      className={`mb-6 text-sm ${className}`}
    >
      <ol className="inline">
        {items.map((item, index) => {
          const isLast = index === items.length - 1

          return (
            <li key={index} className="inline">
              {item.href && !isLast ? (
                <Link
                  href={item.href}
                  className="text-muted-foreground transition-colors hover:text-foreground"
                  title={item.label}
                >
                  {item.label}
                </Link>
              ) : (
                <span
                  className={
                    isLast
                      ? 'font-medium text-foreground'
                      : 'text-muted-foreground'
                  }
                  aria-current={isLast ? 'page' : undefined}
                >
                  {item.label}
                </span>
              )}

              {!isLast && (
                <ChevronRight
                  className="mx-1.5 inline size-4 align-[-0.2em] text-muted-foreground"
                  aria-hidden="true"
                />
              )}
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
