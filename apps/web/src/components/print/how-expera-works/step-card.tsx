type Props = {
  index: number
  title: string
  description: string
}

export function StepCard({
  index, title, description
}: Props) {
  return (
    <div className="flex gap-3 rounded-[10px] border border-[#e4e4e7] bg-white px-4 py-3">
      <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-[#e4e4e7] text-xs font-semibold text-[#48484e]">
        {index}
      </div>
      <div>
        <p className="text-sm font-semibold text-[#0a0a0b]">{title}</p>
        <p className="mt-0.5 text-xs leading-relaxed text-[#48484e]">{description}</p>
      </div>
    </div>
  )
}
