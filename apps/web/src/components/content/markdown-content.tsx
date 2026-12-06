'use client'

import {
  createContext, useContext
} from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeSanitize from 'rehype-sanitize'

import { AppLink } from '@/components/ui/app-link'

type Props = {
  content: string
}

const LIST_BASE_CLASS = 'grid gap-2 text-base text-muted-foreground'

const ListTypeContext = createContext<'ul' | 'ol'>('ul')

function MarkdownListItem({ children }: { children: React.ReactNode }) {
  const listType = useContext(ListTypeContext)

  if (listType === 'ol') {
    return (
      <li className="flex items-start gap-2 [counter-increment:list-counter] before:font-medium before:text-foreground/60 before:content-[counter(list-counter)_')']">
        <span>{children}</span>
      </li>
    )
  }

  return (
    <li className="flex items-start gap-2">
      <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-foreground/60" />
      <span>{children}</span>
    </li>
  )
}

export function MarkdownContent({ content }: Props) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      rehypePlugins={[rehypeSanitize]}
      components={{
        h2: ({ children }) => (
          <h2 className="text-xl font-semibold tracking-tight text-foreground">
            {children}
          </h2>
        ),
        p: ({ children }) => (
          <p className="text-base leading-7 text-muted-foreground">
            {children}
          </p>
        ),
        ul: ({ children }) => (
          <ListTypeContext.Provider value="ul">
            <ul className={LIST_BASE_CLASS}>
              {children}
            </ul>
          </ListTypeContext.Provider>
        ),
        ol: ({ children }) => (
          <ListTypeContext.Provider value="ol">
            <ol className={`${LIST_BASE_CLASS} [counter-reset:list-counter]`}>
              {children}
            </ol>
          </ListTypeContext.Provider>
        ),
        li: ({ children }) => <MarkdownListItem>{children}</MarkdownListItem>,
        strong: ({ children }) => (
          <strong className="font-semibold text-foreground">
            {children}
          </strong>
        ),
        a: ({
          href, children
        }) => {
          if (!href) {
            return <>{children}</>
          }

          return <AppLink href={href}>{children}</AppLink>
        },
      }}
    >
      {content}
    </ReactMarkdown>
  )
}
