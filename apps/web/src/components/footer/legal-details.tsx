'use client'

import {
  useRef, useState
} from 'react'
import { ChevronDown } from 'lucide-react'

import { CollapseSection } from '@/components/ui/collapse-section'
import { scrollElementIntoView } from '@/lib/scroll'
import { cn } from '@/lib/utils'

type Props = {
  /** Строка-триггер: «Управляется ИП …» — она же заголовок блока. */
  operatedBy: string
  address: string
  taxIdLine: string
}

/**
 * Реквизиты оператора в футере: по умолчанию виден только оператор, адрес и
 * идентификационный номер раскрываются по клику. Нужны они редко, а в футере
 * занимали три строки из пяти.
 */
export function FooterLegalDetails({
  operatedBy, address, taxIdLine
}: Props) {
  const [
    open,
    setOpen
  ] = useState(false)
  const detailsRef = useRef<HTMLDivElement>(null)

  const hasDetails = Boolean(address || taxIdLine)

  // Футер — последний блок страницы: раскрытые строки часто оказываются за
  // нижним краем, и кажется, что клик ничего не дал. Подводим их после
  // анимации, а не во время, чтобы не было двух движений подряд.
  const handleTransitionComplete = (isOpen: boolean) => {
    if (!isOpen) {
      return
    }
    const element = detailsRef.current
    if (!element || element.getBoundingClientRect().bottom <= window.innerHeight) {
      return
    }
    scrollElementIntoView(element, { block: 'end' })
  }

  if (!hasDetails) {
    return <p>{operatedBy}</p>
  }

  return (
    <div className="flex flex-col gap-1">
      <button
        type="button"
        onClick={() => setOpen((current) => !current)}
        aria-expanded={open}
        aria-controls="footer-legal-details"
        className="inline-flex cursor-pointer items-center gap-1 text-left transition-colors hover:text-foreground md:justify-end md:text-right"
      >
        <span>{operatedBy}</span>
        <ChevronDown
          className={cn('size-3.5 shrink-0 transition-transform duration-200', open && 'rotate-180')}
          aria-hidden="true"
        />
      </button>

      <CollapseSection open={open} onTransitionComplete={handleTransitionComplete}>
        <div
          ref={detailsRef}
          id="footer-legal-details"
          className="flex flex-col gap-1 scroll-mb-4"
        >
          {address ? <p>{address}</p> : null}
          {taxIdLine ? <p>{taxIdLine}</p> : null}
        </div>
      </CollapseSection>
    </div>
  )
}
