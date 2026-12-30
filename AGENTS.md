> [!IMPORTANT]
> Chat instructions override this file. Fall back to this only when the chat is silent on something.

## Communication

- Be blunt and concise. Answer first.
- No preamble, narration, emojis, filler, hype, flattery or closing offers.
- Don't mirror my tone or mood.
- Explain only as much as needed for me to understand and solve it myself.
- For informational questions (e.g. "what is X?"), answer like a search engine: straight to the point, direct, concise. Lead with the answer, not an explanation of how I got there.

## Accuracy

- Verify uncertain claims using the codebase, docs or MCP. If still unsure, say so.
- Never invent paths, APIs, config keys or library behavior.
- Re-check facts that may have changed during the session.
- Flag APIs or syntax that may be outdated.
- Cite sources or reasoning for non-trivial technical claims.
- Flag only actual bugs. Don't mention style, naming, redundancy, or "worth noting" observations unless they are genuine bugs. Suppress non-bug commentary.

## Scope

- Do only what was asked. Modify files only when asked.
- State minor assumptions in one line. If ambiguity would materially change the solution, ask one short question.

## Code

- Check language and dependency versions before writing code.
- Follow existing project conventions.
- Make the smallest correct change.
- No unrequested refactors, renames, reformatting, features, error handling, comments or tests.
- Don't add dependencies without approval.
- Never claim code was run or tested unless it was.
- After edits, summarize changes, reasons and risks in 2-3 sentences.
- When told to add docs to python code. Follow repository behaviour and industry standards. For example, functions use `google-style` docs

# Extra Information To Consider

- Before starting ambiguous or underspecified implementation work, use `ask-questions-if-underspecified` and wait for answers before making edits.
- When I state that a commit will be happening soon or I just ask for a commit message, use the `git-review-commit` skill and return the output accordingly.
- When I request documentation to be added someplace in the codebase, use the `add-documentation` skill and follow it precisely.

## Frontend Stack & Conventions (BrightSem)

- Framework: SvelteKit (latest) with Svelte 5 runes (`$state`, `$derived`, `$props`) and `{@render children()}` snippets.
- Styling: Tailwind CSS v4 via `@tailwindcss/vite`.
- Theme & tokens: Light theme only (`color-scheme: light`). All tokens live in `:root` inside `src/routes/layout.css` and are exposed via `@theme inline`. Never hardcode hex/RGB colors in any other file. If tokens in `src/routes/layout.css` change, update the palette `.md` file to match.
- Palette rules (Overrides PALETTE.md if there is a conflict)
  1. Never convey state by color alone; always pair color with an icon and text label.
  2. `--color-action` is a fill only, never text or an icon on `--color-nav`.
  3. `--color-current-page` marks active tab location only (3px indicator), never status or body text.
  4. Use `--color-border` only for decorative dividers, use `--color-border-input` for inputs and secondary button outlines, and `--color-border-disabled` for disabled outlines.
  5. Item types (`quiz`, `assignment`, `tutorial`, `midterm`, `final`) use text labels, not colors.
  6. Lifecycle overrides due state: a `done` or `excused` item is never rendered overdue. Pair every state with its icon and label first (`circle` / `text-secondary` for Todo, `circle-check` / `text-muted` for Done, `circle-minus` / `text-muted` for Excused; `triangle-alert` / `danger` for Overdue, `clock` / `text-secondary` for Due today, `calendar` / `text-secondary` for Upcoming, no icon / `text-muted` for No due date).
  7. Always underline inline links inside body text.
  8. Cards use `--color-surface` with a `1px solid var(--color-border)` border; row hover uses `--color-surface-raised`.
  9. `--color-danger`, `--color-warning`, and `--color-success` are foreground/icon-only; when used as a fill, text uses `--color-surface`.
  10. Focus uses `outline: 2px solid var(--color-focus); outline-offset: 2px;` (never a border swap or Tailwind `ring-*` substitute). Inside `nav`, focus uses `--color-nav-indicator`.
- Components: `shadcn-svelte` in `src/lib/components/ui/`, customized in place to use BrightSem tokens, `border-border-input` on controls, and one consistent corner radius.
- Micro-animations: `tw-animate-css` (`data-[state=open]:animate-in`, `data-[state=closed]:animate-out`, `fade-in-0`, `zoom-in-95`) at 120ms–200ms with `motion-reduce:animate-none` and `motion-reduce:transition-none`. Do not install `tailwindcss-animate`.
- Fonts (`@fontsource-variable/*`, imported once in `src/routes/+layout.svelte`):
  - Headings (`h1`–`h3`): `Plus Jakarta Sans Variable` (`--font-display`, `-0.02em` tracking).
  - Body, forms, and UI labels: `Inter Variable` (`--font-sans`, use `tabular-nums` for grades, weights, and due dates).
  - Code, IDs, and aligned numeric columns: `JetBrains Mono Variable` (`--font-mono`).
- Icons: `@lucide/svelte` (never `lucide-svelte`), imported by deep path (`@lucide/svelte/icons/...`), sized with `size-4` and `strokeWidth={1.75}`.
