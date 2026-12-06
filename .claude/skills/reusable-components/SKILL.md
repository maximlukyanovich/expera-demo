---
name: reusable-components
description: Build reusable components and utilities to avoid duplicating implementations and keep a single source of truth. Mandatory when working on UI. Consider it when developing any new feature that may need a reusable element.
---

# reusable-components

## Core rule

When a new, potentially reusable element is needed, extract it into a separate
component that can be used elsewhere in the project. Before writing something
new, check whether it already exists — a primitive in `components/ui/`, a
shared component, or a helper in `lib/`. Do not create a second implementation
of something the codebase already provides (that is exactly what `/sync`
surfaces after a branch merge). Reuse improves structure, eases maintenance,
and keeps a single source of truth.

Use **context7** to fetch up-to-date specs/APIs when building on a library
rather than guessing from memory.

## UI component foundation

UI components should be based on **shadcn/ui** where possible, for a consistent
design and easy integration with existing interface elements. Primitives in
`apps/web/src/components/ui/` are accessibility/behaviour primitives — style on
top via `className` or a thin wrapper; do not copy-paste their classes into raw
elements (see `apps/web/CLAUDE.md` — "no raw form controls", theme tokens).

Extract a wrapper when: the same UI pattern appears a **second** time; business
logic/state is needed on top of a primitive; or a combination of primitives
(Card + Badge + Button) repeats.

### Examples

Buttons, headings, content-page layouts, section headers, cards, and other
interface elements.

## Utilities and functions

Beyond UI, extract utilities/functions useful across the project.

### Examples

Date handling, data validation, error handling, formatting, and other shared
tasks.
