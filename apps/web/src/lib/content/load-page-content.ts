import path from 'node:path'
import {
  access, readFile
} from 'node:fs/promises'

type ContentPayload = {
  title: string
  description?: string
  body: string
}

export async function loadPageContent(
  locale: string,
  slug: string,
  replacements?: Record<string, string>
): Promise<ContentPayload> {
  const root = process.cwd()
  const candidates = [
    path.join(root, 'apps', 'web', 'src', 'content', 'pages', slug),
    path.join(root, 'src', 'content', 'pages', slug),
  ]

  const baseDir = await (async () => {
    for (const dir of candidates) {
      try {
        await access(dir)
        return dir
      } catch {
        continue
      }
    }
    return candidates[0]
  })()

  const localePath = path.join(baseDir, `${locale}.md`)
  const fallbackPath = path.join(baseDir, 'ru.md')

  const resolvedPath = await access(localePath)
    .then(() => localePath)
    .catch(() => fallbackPath)

  const rawFile = await readFile(resolvedPath, 'utf-8')
  const raw = applyReplacements(rawFile, replacements)
  const lines = raw.split('\n')

  const firstNonEmptyIndex = lines.findIndex((line) => line.trim().length > 0)
  const rawTitle = firstNonEmptyIndex >= 0 ? lines[firstNonEmptyIndex].trim() : slug
  const title = rawTitle.replace(/^#+\s*/u, '').trim()
  const bodyLines = lines.slice(firstNonEmptyIndex + 1)
  const descriptionLineIndex = bodyLines.findIndex((line) => (
    line.trim().length > 0 && !line.startsWith('#') && !line.startsWith('-')
  ))
  const descriptionLine = descriptionLineIndex >= 0
    ? bodyLines[descriptionLineIndex]?.trim()
    : undefined

  if (descriptionLineIndex >= 0) {
    bodyLines[descriptionLineIndex] = ''
  }

  const body = bodyLines.join('\n').trim()

  return {
    title,
    description: descriptionLine,
    body,
  }
}

export type { ContentPayload }

// Подставляет значения `{{key}}` из replacements. Строки-пункты списка (начинаются с "- "),
// которые после подстановки заканчиваются на "N/A"-маркер (пустое значение после двоеточия) —
// удаляются целиком, чтобы не показывать «Tax ID: » без значения.
function applyReplacements(raw: string, replacements?: Record<string, string>): string {
  if (!replacements) {
    return raw
  }

  let result = raw.replace(/\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}/g, (_, key: string) => {
    return Object.prototype.hasOwnProperty.call(replacements, key) ? replacements[key] : ''
  })

  // Удалить пустые list-пункты: "- Label: " (без значения).
  result = result
    .split('\n')
    .filter((line) => !/^\s*-\s+[^:]+:\s*$/.test(line))
    .join('\n')

  return result
}
