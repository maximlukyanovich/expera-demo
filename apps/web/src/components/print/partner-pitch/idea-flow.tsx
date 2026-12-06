type Props = {
  title: string
  steps: string[]
}

export function IdeaFlow({
  title, steps
}: Props) {
  return (
    <div className="rounded-[10px] border border-[#e4e4e7] p-4">
      <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-[#71717a]">
        {title}
      </p>
      <div className="flex items-center gap-0">
        {steps.map((step, i) => (
          <div key={i} className="flex items-center gap-0">
            <div className="flex-1 rounded-[8px] border border-[#e4e4e7] bg-[#fafafa] px-3 py-2 text-center">
              <span className="text-xs font-medium text-[#0a0a0b]">{step}</span>
            </div>
            {i < steps.length - 1 && (
              <span className="shrink-0 px-2 text-sm text-[#d4d4d8]">→</span>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
