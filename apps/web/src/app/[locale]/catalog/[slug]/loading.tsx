import { ExperienceDetailSkeleton } from '@/components/catalog/experience-detail-skeleton'
import {
  Container,
  Section,
} from '@/components/layout'

export default function LoadingExperiencePage() {
  return (
    <Container padded>
      <Section>
        <ExperienceDetailSkeleton />
      </Section>
    </Container>
  )
}