type HighlightCard = {
  title: string
  description: string
}

type Props = {
  title: string
  cards: HighlightCard[]
}

export function HowExperaWorksHighlights({
  title, cards
}: Props) {
  return (
    <div className="rounded-[10px] border border-[#e4e4e7] p-4">
      <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-[#71717a]">
        {title}
      </p>
      <div className="grid grid-cols-2 gap-2">
        {cards.map((card) => (
          <div
            key={card.title}
            className="rounded-[8px] border border-[#e4e4e7] bg-[#fafafa] p-3"
          >
            <p className="text-xs font-semibold text-[#0a0a0b]">{card.title}</p>
            <p className="mt-0.5 text-[11px] leading-relaxed text-[#48484e]">
              {card.description}
            </p>
          </div>
        ))}
      </div>
    </div>
  )
}
