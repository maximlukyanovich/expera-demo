type Props = {
  title: string
  steps: string[]
}

export function WorkSteps({
  title, steps
}: Props) {
  return (
    <div className="rounded-[10px] border border-[#e4e4e7] p-4">
      <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-[#71717a]">
        {title}
      </p>
      <div className="flex flex-col gap-1.5">
        {steps.map((step, i) => (
          <div key={i} className="flex flex-col gap-1.5">
            <div className="flex items-center gap-2.5">
              <div className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#0a0a0b] text-[10px] font-semibold text-white">
                {i + 1}
              </div>
              <span className="text-xs text-[#0a0a0b]">{step}</span>
            </div>
            {i < steps.length - 1 && (
              <div className="ml-[8px] pl-[4px] text-[#d4d4d8] text-[10px] leading-none">↓</div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
