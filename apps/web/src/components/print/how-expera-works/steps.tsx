import { StepCard } from './step-card'

type Step = {
  title: string
  description: string
}

type Props = {
  steps: Step[]
}

export function HowExperaWorksSteps({ steps }: Props) {
  return (
    <div className="flex flex-col gap-1.5">
      {steps.map((step, i) => (
        <div key={i} className="flex flex-col gap-1.5">
          <StepCard
            index={i + 1}
            title={step.title}
            description={step.description}
          />
          {i < steps.length - 1 && (
            <div className="flex justify-center text-[#d4d4d8] text-sm leading-none">
              ↓
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
