type Props = {
  title: string
  description: string
}

export function HowExperaWorksAfterUse({
  title, description
}: Props) {
  return (
    <div className="rounded-[10px] border border-[#e4e4e7] bg-[#fafafa] p-4">
      <p className="mb-1.5 text-xs font-semibold text-[#0a0a0b]">{title}</p>
      <p className="text-[11px] leading-relaxed text-[#48484e]">{description}</p>
    </div>
  )
}
