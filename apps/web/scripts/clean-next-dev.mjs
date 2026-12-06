import { rm } from 'node:fs/promises'
import { join } from 'node:path'

const nextDevDir = join(process.cwd(), '.next', 'dev')

await rm(nextDevDir, { recursive: true, force: true })
