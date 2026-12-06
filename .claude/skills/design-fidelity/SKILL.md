---
name: design-fidelity
description: When a design, mockup, Figma frame, or screenshot is provided, reproduce it exactly — study every element (spacing, tokens, states, typography) and match it 1:1 rather than approximating by eye. Use whenever building or editing UI against a visual reference.
---

# design-fidelity

When a visual reference exists (Figma, mockup, screenshot, an existing screen
to match), the job is to reproduce it faithfully — not to approximate from
memory or "close enough". Small deviations compound into an inconsistent UI.

## When a design reference is provided

- **Read the actual source, not a mental model.** Open the Figma frame /
  screenshot and inspect real values: spacing, sizes, radii, colours,
  font-size + line-height + letter-spacing, borders, shadows. For Figma use
  the Figma MCP (`get_design_context` / `get_variable_defs` / `get_screenshot`)
  to pull exact tokens and measurements.
- **Study every element** in the frame before coding — don't stop at the
  obvious ones. Icons, dividers, empty/hover/disabled states, and edge spacing
  are the parts most often missed.
- **Map design values to theme tokens**, don't hardcode. Colours →
  `bg-background` / `text-foreground` / `text-muted-foreground` / `border-border`
  etc.; radii → `rounded-[var(--radius-lg|md|sm)]`. If the design introduces a
  value with no matching token, surface it — don't scatter raw hex/px.
- **Reproduce all interactive states** the design specifies (default, hover,
  focus, active, disabled) plus `cursor-pointer` on clickable elements.
- **Reuse existing primitives** (`components/ui/*`, shared components) instead
  of rebuilding — match the design *through* the design system, not around it
  (see skill `reusable-components`).
- **Verify against the reference** in the browser via Playwright MCP, side by
  side — spacing and type are easy to get subtly wrong (see skill
  `testing-and-verification`).
- An agreed one-off deviation is not a precedent — note it, don't let it drift
  into other screens.

## When there is NO design yet (current state of this project)

There is no dedicated design system / Figma library in this repo yet. Until a
reference is provided:

- Follow the shadcn/ui + Tailwind token conventions in `apps/web/CLAUDE.md`
  (semantic tokens, radius variables, the shared form-control background,
  loading/skeleton patterns).
- Keep new UI consistent with the nearest existing screens rather than
  inventing a new visual language.
- Do **not** invent copy, imagery, or placeholder art that pretends to be
  final design. Flag what needs a real design decision.
- The moment a real reference appears, switch to the fidelity rules above.
