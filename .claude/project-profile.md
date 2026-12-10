# Профиль проекта для mluk-repo

Ключи, которые читают команды `mluk-repo` (`/mluk-repo:promote`, `create-pr`,
`next` и др.). Ключ, которого здесь нет, берёт значение по умолчанию из
справочника плагина (`reference/profile.md`). Локальные отличия одного клона —
в `.claude/project-profile.local.md` (вне git).

## Repository

- `chain`: `feat|fix|refactor|chore|docs|perf/* → develop → staging → main`
  (деплой: `staging` и `main` — автодеплой при пуше, см. CLAUDE.md)
