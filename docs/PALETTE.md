# Overview

BrightSem has only a light theme, which is based on the Brightspace palette. Every required token pair in the Contrast section passes WCAG 2.1 AA text (1.4.3) and non-text (1.4.11) contrast at the time of writing.

## Tokens

These are the variables to be used as tokens. DO NOT HARDCODE ANYTHING IN OTHER FILES.

> [!IMPORTANT]
> If the token file that contains these variables is altered, the same change must be reflected in this .md file to keep things consistent.

```css
:root {
  color-scheme: light;

  --color-bg: #f6f7f8;
  --color-surface: #ffffff;
  --color-surface-raised: #f1f5fb;

  --color-nav: #313130;
  --color-on-nav: #ffffff;
  --color-nav-indicator: #29a6ff;

  --color-border: #e3e9f1;
  --color-border-input: #6e7477;
  --color-border-disabled: #cdd5dc;

  --color-text: #202122;
  --color-text-secondary: #494c4e;
  --color-text-muted: #5f6569;
  --color-text-disabled: #90989d;

  --color-action: #006fbf;
  --color-action-hover: #0062a8;
  --color-action-active: #004489;
  --color-on-action: #ffffff;
  --color-link: #006fbf;
  --color-focus: #006fbf;
  --color-current-page: #006fbf;

  --color-danger: #cd2026;
  --color-warning: #7a4300;
  --color-success: #027a21;

  --color-course-1: #4a7c59;
  --color-course-2: #6f9a63;
  --color-course-3: #2f6660;

  --color-overlay: rgb(0 0 0 / 60%);

  --color-glass: rgb(255 255 255 / 70%);
  --color-glass-border: rgb(0 0 0 / 6%);
  --shadow-glass: 0 4px 24px rgb(0 0 0 / 6%);
}
```

## Usage

| Token                  | Use for                                    |
| ---------------------- | ------------------------------------------ |
| `bg`                   | Page background                            |
| `surface`              | Cards, top header                          |
| `surface-raised`       | Hover, menus                               |
| `nav` / `on-nav`       | Navigation bar and its text                |
| `nav-indicator`        | 3px indicator and focus outline on `nav`   |
| `border`               | Decorative dividers only                   |
| `border-input`         | Input and secondary button outlines        |
| `border-disabled`      | Disabled control outlines                  |
| `text`                 | Body text and headings                     |
| `text-secondary`       | Labels, inactive tabs, item statuses       |
| `text-muted`           | Metadata                                   |
| `text-disabled`        | Disabled control text                      |
| `action` / `on-action` | Primary button fill and its text           |
| `action-hover`         | Primary button hover fill                  |
| `action-active`        | Primary button pressed fill                |
| `link`                 | Links                                      |
| `focus`                | 2px focus outline with 2px offset          |
| `current-page`         | 3px indicator on the active tab            |
| `danger`               | Errors, target out of reach, overdue items |
| `warning`              | Weights not summing to 100                 |
| `success`              | Target secured                             |
| `course-1` to `3`      | Decorative course card bands, never text   |
| `overlay`              | Modal and menu scrim                       |
| `glass`                | Floating glass pill background, over `bg` or `surface` |
| `glass-border`         | Decorative border on glass surfaces        |
| `shadow-glass`         | Shadow under glass surfaces                |

## Rules

1. Never show a state by color alone. Always pair it with an icon and a text label.
2. `action` is a fill only, never text or an icon on `nav`.
3. `current-page` marks location only, never status or body text.
4. `border` is too faint to identify a control. Use `border-input`.
5. Item types (quiz, assignment, tutorial, midterm, final) get labels, not colors.
6. Item lifecycle and due state are told apart by icon and label first; color is reinforcement only, never the sole cue.
7. Inline links in body text are always underlined. Nav items, buttons, and standalone links are identified by context, not color.
8. Cards use `surface` plus a 1px `border`; row hover uses `surface-raised`.
9. `danger`, `warning`, and `success` are foreground/icon-only. As a fill, the label uses `surface`.
10. Focus uses `outline` with `outline-offset: 2px`, never a border swap (`focus` matches `action`, so the offset is required). On `nav`, use `nav-indicator`.

## Item status

Icons are from the Tabler outline set but they can come from other places. Until the frontend has begun to be implemented, this remains an open topic.

Lifecycle and due state are separate. Lifecycle is the item's stored status; due state is derived from its due date. Lifecycle overrides due state: a `done` or `excused` item is never rendered overdue.

| Lifecycle | Icon           | Color            |
| --------- | -------------- | ---------------- |
| Todo      | `circle`       | `text-secondary` |
| Done      | `circle-check` | `text-muted`     |
| Excused   | `circle-minus` | `text-muted`     |

| Due state   | Icon             | Color            |
| ----------- | ---------------- | ---------------- |
| Overdue     | `alert-triangle` | `danger`         |
| Due today   | `clock`          | `text-secondary` |
| Upcoming    | `calendar`       | `text-secondary` |
| No due date | (none)           | `text-muted`     |

## Contrast

Minimums: 4.5:1 for text, 3:1 for control outlines and indicators.

| Color             | on `bg` | on `surface` | on `surface-raised` |
| ----------------- | ------- | ------------ | ------------------- |
| `text`            | 15.04   | 16.13        | 14.74               |
| `text-secondary`  | 8.07    | 8.65         | 7.91                |
| `text-muted`      | 5.51    | 5.91         | 5.40                |
| `link`            | 4.86    | 5.22         | 4.77                |
| `danger`          | 5.11    | 5.48         | 5.01                |
| `warning`         | 7.44    | 7.98         | 7.30                |
| `success`         | 5.14    | 5.51         | 5.04                |
| `border-input`    | 4.42    | 4.74         | 4.34                |
| `current-page`    | 4.86    | 5.22         | 4.77                |
| `action`          | 4.86    | 5.22         | 4.77                |
| `text-disabled`   | 2.73    | 2.93         | 2.68                |
| `border-disabled` | 1.38    | 1.48         | 1.36                |
| `border`          | 1.14    | 1.22         | 1.12                |

On `nav`: `on-nav` is 13.02:1 and `nav-indicator` is 4.96:1.

`on-action` on `action` is 5.22:1, on `action-hover` 6.34:1, and on `action-active` 9.60:1.

Disabled controls are exempt from 1.4.3 and 1.4.11; `text-disabled` and `border-disabled` are listed for reference only. `border` is decorative and is not subject to the 3:1 control requirement.
