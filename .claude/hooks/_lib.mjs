// Shared helpers for the PostToolUse hooks under this folder.
//
// Claude Code sends the hook a JSON payload on stdin (see
// https://code.claude.com/docs/en/hooks). For Write / Edit calls the
// path is at `tool_input.file_path`; for any other tool we bail out
// silently. `CLAUDE_PROJECT_DIR` is the env var Claude exposes for
// the project root.

import { relative, resolve } from 'node:path'

const PROJECT_DIR = process.env.CLAUDE_PROJECT_DIR ?? process.cwd()

async function readStdin() {
  return new Promise((resolveStdin, rejectStdin) => {
    if (process.stdin.isTTY) {
      resolveStdin('')
      return
    }
    let buffer = ''
    process.stdin.setEncoding('utf8')
    process.stdin.on('data', (chunk) => {
      buffer += chunk
    })
    process.stdin.on('end', () => resolveStdin(buffer))
    process.stdin.on('error', rejectStdin)
  })
}

/**
 * Resolve the file just written / edited, or `null` when the hook
 * should not run (non-Write/Edit tool, malformed payload, missing
 * path). Caller treats `null` as "exit 0 immediately".
 */
export async function readWriteToolInput() {
  const raw = await readStdin()
  if (!raw.trim()) return null
  let payload
  try {
    payload = JSON.parse(raw)
  } catch {
    return null
  }
  const toolName = payload?.tool_name
  if (toolName !== 'Write' && toolName !== 'Edit') return null
  const filePath = payload?.tool_input?.file_path
  if (typeof filePath !== 'string' || filePath.length === 0) return null
  const absolute = resolve(PROJECT_DIR, filePath)
  return {
    absolute,
    relative: relative(PROJECT_DIR, absolute).split('\\').join('/'),
    projectDir: PROJECT_DIR,
  }
}

/** Print a single block to stderr and exit with the blocking code. */
export function fail(message) {
  process.stderr.write(`${message}\n`)
  process.exit(2)
}
