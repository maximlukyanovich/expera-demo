import { useTranslations } from 'next-intl'

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion'
import {
  Alert, AlertDescription
} from '@/components/ui/alert'
import { MarkdownContent } from '@/components/content/markdown-content'

export function FAQSection() {
  const t = useTranslations('faq')
  const items = t.raw('items') as Array<{ question: string; answer: string }>

  return (
    <div className="space-y-8">
      <Accordion type="single" collapsible className="w-full space-y-4">
        {items.map((item, index) => (
          <AccordionItem key={index} value={`item-${index}`}>
            <AccordionTrigger className="text-left">
              {item.question}
            </AccordionTrigger>
            <AccordionContent className="text-muted-foreground">
              <div className="grid gap-3">
                <MarkdownContent content={item.answer} />
              </div>
            </AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>

      <div className="space-y-3">
        <Alert variant="info">
          <AlertDescription className="font-medium">
            {t('hint1')}
          </AlertDescription>
        </Alert>
        <Alert variant="success">
          <AlertDescription className="font-medium">
            {t('hint2')}
          </AlertDescription>
        </Alert>
        <Alert variant="warning">
          <AlertDescription className="font-medium">
            {t('hint3')}
          </AlertDescription>
        </Alert>
      </div>
    </div>
  )
}
