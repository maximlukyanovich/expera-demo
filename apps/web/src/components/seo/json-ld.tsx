type Props<Data extends Record<string, unknown>> = {
  data: Data
  id?: string
}

function safeJsonStringify(value: unknown): string {
  return JSON.stringify(value).replace(/</g, '\\u003c')
}

export function JsonLd<Data extends Record<string, unknown>>({
  data, id
}: Props<Data>) {
  return (
    <script
      id={id}
      type="application/ld+json"
      // JSON-LD must be inlined; we still escape '<' to avoid closing the script tag.
      dangerouslySetInnerHTML={{ __html: safeJsonStringify(data) }}
    />
  )
}

export type { Props as JsonLdProps }
