import Image from 'next/image'

import { SITE_NAME } from '@/lib/constants'

import { IdeaFlow } from './idea-flow'
import { WorkSteps } from './work-steps'

type BenefitItem = { title: string; description: string }

export type PartnerPitchData = {
  header: { title: string }
  idea: { title: string; steps: string[] }
  howItWorks: { title: string; steps: string[] }
  benefits: { title: string; items: BenefitItem[] }
  conditions: { title: string; items: string[] }
  example: { title: string; certificate: string; steps: string[]; footnote: string }
  howToStart: { title: string; text: string }
  contacts: { title: string; email: string; phone: string; phoneNote: string }
}

type Props = {
  data: PartnerPitchData
}

export function PartnerPitchCanvas({ data }: Props) {
  return (
    /*
     * A4 при 96dpi = 794×1123px.
     * На экране — фиксированный canvas; при печати браузер масштабирует под реальный A4.
     */
    <div className="w-[794px] bg-white p-[36px] flex flex-col gap-3">

      {/* 1. Заголовок */}
      <div className="flex items-center justify-between border-b border-[#e4e4e7] pb-3">
        <div className="flex items-center gap-2">
          <Image src="/logo.png" alt={SITE_NAME} width={24} height={24} className="h-6 w-6" />
          <h1 className="text-base font-bold leading-snug text-[#0a0a0b]">
            {data.header.title}
          </h1>
        </div>
        <span className="text-xs text-[#71717a]">expera.ge</span>
      </div>

      {/* 2. В чём идея */}
      <IdeaFlow title={data.idea.title} steps={data.idea.steps} />

      {/* 3. Как это работает */}
      <WorkSteps title={data.howItWorks.title} steps={data.howItWorks.steps} />

      {/* 4. Почему выгодно */}
      <div className="rounded-[10px] border border-[#e4e4e7] p-4">
        <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-[#71717a]">
          {data.benefits.title}
        </p>
        <div className="grid grid-cols-2 gap-2">
          {data.benefits.items.map((item) => (
            <div key={item.title} className="rounded-[8px] border border-[#e4e4e7] bg-[#fafafa] p-2.5">
              <p className="text-xs font-semibold text-[#0a0a0b]">{item.title}</p>
              <p className="mt-0.5 text-[11px] leading-relaxed text-[#48484e]">{item.description}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Нижняя строка: условия + пример (50/50) */}
      <div className="grid grid-cols-2 gap-3">

        {/* 5. Важные условия */}
        <div className="rounded-[10px] border border-[#e4e4e7] p-3.5">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[#71717a]">
            {data.conditions.title}
          </p>
          <ul className="flex flex-col gap-1.5">
            {data.conditions.items.map((item) => (
              <li key={item} className="flex items-start gap-1.5 text-[11px] text-[#0a0a0b]">
                <span className="mt-px shrink-0 text-[#71717a]">—</span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* 6. Пример */}
        <div className="rounded-[10px] border border-[#e4e4e7] bg-[#fafafa] p-3.5">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[#71717a]">
            {data.example.title}
          </p>
          <p className="mb-2 text-xs font-semibold text-[#0a0a0b]">{data.example.certificate}</p>
          <div className="flex flex-col gap-1">
            {data.example.steps.map((step, i) => (
              <div key={i} className="flex flex-col gap-1">
                <div className="flex items-center gap-1.5 text-[11px] text-[#0a0a0b]">
                  <span className="text-[#71717a]">→</span>
                  <span>{step}</span>
                </div>
              </div>
            ))}
          </div>
          <p className="mt-2 text-[10px] leading-relaxed text-[#71717a]">{data.example.footnote}</p>
        </div>
      </div>

      {/* 7. Как начать + 8. Контакты (строка) */}
      <div className="grid grid-cols-2 gap-3">

        {/* 7. Как начать */}
        <div className="rounded-[10px] border border-[#e4e4e7] p-3.5">
          <p className="mb-1.5 text-xs font-semibold text-[#0a0a0b]">{data.howToStart.title}</p>
          <p className="text-[11px] leading-relaxed text-[#48484e]">{data.howToStart.text}</p>
        </div>

        {/* 8. Контакты */}
        <div className="rounded-[10px] border border-[#e4e4e7] p-3.5">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[#71717a]">
            {data.contacts.title}
          </p>
          <div className="flex flex-col gap-1">
            <a href={`mailto:${data.contacts.email}`} className="text-xs font-medium text-[#0a0a0b]">
              {data.contacts.email}
            </a>
            <div className="flex items-center gap-1.5">
              <span className="text-xs font-medium text-[#0a0a0b]">{data.contacts.phone}</span>
              <span className="text-[11px] text-[#71717a]">({data.contacts.phoneNote})</span>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between border-t border-[#e4e4e7] pt-2.5">
        <span className="text-xs font-medium text-[#0a0a0b]">Expera</span>
        <span className="text-xs text-[#71717a]">expera.ge</span>
      </div>
    </div>
  )
}
