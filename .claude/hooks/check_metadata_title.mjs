#!/usr/bin/env node
// PostToolUse hook: catch a hardcoded string title in Next.js route
// metadata — both `export const metadata = { title: '…' }` and the
// `generateMetadata` return shape — so a page's tab title respects
// the active locale (ru/en/ka) instead of being hardcoded, bypassing i18n.
//
// Only fires for `apps/web/src/app/**/page.tsx`. Allowed shapes:
//   title: t('page.title')
//   title: `${...}`
//   title: someVariable
// Disallowed: a plain string / number literal.
import { readFile } from 'node:fs/promises'

import { fail, readWriteToolInput } from './_lib.mjs'

const MAX_HITS_SHOWN = 5

const input = await readWriteToolInput()
if (!input) process.exit(0)
if (!/^apps\/web\/src\/app\/.+\/page\.tsx$/.test(input.relative)) process.exit(0)

let content
try {
  content = await readFile(input.absolute, 'utf8')
} catch {
  process.exit(0)
}

const hits = []
// `title:` followed by whitespace and a single- or double-quoted
// literal. Backticks (template strings) are intentionally excluded —
// they often hold legitimate interpolated copy.
const literalTitlePattern = /title\s*:\s*['"][^'"]+['"]/g
let match
while ((match = literalTitlePattern.exec(content)) !== null) {
  // Confirm we are inside a metadata-related block — look back at the
  // preceding 400 chars for the relevant identifiers. Avoids false
  // positives on unrelated `title:` properties (e.g. HTML `title` on
  // an icon).
  const before = content.slice(Math.max(0, match.index - 400), match.index)
  if (!/\b(metadata|generateMetadata|Metadata)\b/.test(before)) continue
  const lineNum = content.slice(0, match.index).split('\n').length
  hits.push(`  ${input.relative}:${lineNum}  ${match[0]}`)
  if (hits.length >= MAX_HITS_SHOWN) break
}

if (hits.length) {
  fail(
    `[hook:metadata-title] hardcoded title in metadata — use \`getTranslations\` + \`t('page.title')\` so the tab title respects the locale:\n${hits.join('\n')}`,
  )
}
process.exit(0)
