import { HowExperaWorksHeader } from './header'
import { HowExperaWorksSteps } from './steps'
import { HowExperaWorksHighlights } from './highlights'
import { HowExperaWorksAfterUse } from './after-use'
import { HowExperaWorksFooter } from './footer'

export type HowExperaWorksData = {
  header: {
    title: string
    subtitle: string
  }
  steps: Array<{
    title: string
    description: string
  }>
  highlights: {
    title: string
    cards: Array<{
      title: string
      description: string
    }>
  }
  afterUse: {
    title: string
    description: string
  }
}

type Props = {
  data: HowExperaWorksData
}

export function HowExperaWorksCanvas({ data }: Props) {
  return (
    /*
     * A4 при 96dpi = 794×1123px.
     * На экране — фиксированный canvas; при печати браузер масштабирует под реальный A4.
     */
    <div className="w-[794px] bg-white p-[40px] flex flex-col gap-4">
      <HowExperaWorksHeader
        title={data.header.title}
        subtitle={data.header.subtitle}
      />

      <HowExperaWorksSteps steps={data.steps} />

      <HowExperaWorksHighlights
        title={data.highlights.title}
        cards={data.highlights.cards}
      />

      <HowExperaWorksAfterUse
        title={data.afterUse.title}
        description={data.afterUse.description}
      />

      <HowExperaWorksFooter />
    </div>
  )
}
