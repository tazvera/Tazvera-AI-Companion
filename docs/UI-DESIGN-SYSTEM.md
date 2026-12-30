# Tazvera UI Design System

Status: proposed implementation contract  
Scope: companion chat, Saathi, desktop shell, wallet read-only view, chain facts, roadmap and avatar surfaces.

This document defines the shared visual language and layout rules. It is a design contract, not a claim that every screen already implements every component.

## 1. Brand direction

Tazvera should feel like a calm, capable technical companion: deep emerald foundations, restrained green light, warm orange only for the primary action, and readable neutral text. Avoid full-screen saturated green, competing neon accents, unnecessary gradients, and decorative chrome that competes with the task.

### Core color tokens

| Token | Value | Purpose |
|---|---|---|
| `--bg` | `#07130F` | App canvas |
| `--surface` | `#0D1D16` | Main cards and message surfaces |
| `--surface-raised` | `#132A20` | Nested panels and selected surfaces |
| `--line` | `#28513D` | Borders and separators |
| `--text` | `#F2F7F3` | Primary text |
| `--text-muted` | `#A8BDB0` | Secondary text |
| `--accent` | `#65E6A0` | Focus, active state, positive status |
| `--action` | `#F09A52` | Primary action (Send / confirm) |
| `--warning` | `#FFB4A2` | Errors and caution states |

Color rules:

- Emerald is the identity and interaction accent; it is not a background fill for every component.
- Orange is reserved for one primary action in a view. Do not use it for ordinary links, labels and every button.
- A state must not rely on color alone. Pair color with a word, icon, or accessible status text.
- Do not lower text opacity to the point that secondary content becomes unreadable.
- Keep the palette consistent across pages; a surface may use a lighter/darker shade, not a new unrelated hue.

## 2. Typography

- Use system font stacks first: `system-ui`, Segoe UI, and a Devanagari-capable fallback such as Noto Sans Devanagari when installed.
- Do not require a remote font CDN for core UI rendering.
- Body copy: 15–16px with line-height 1.5–1.65.
- Dense metadata: 12–13px; never use it for essential warnings or instructions.
- Page title: 18–22px; section title: 14–16px; large numeric values may scale with `clamp()`.
- Use sentence case for user-facing labels. Avoid all-caps except compact eyebrow metadata.

## 3. Layout and spacing

Use a 4px spacing base: 4, 8, 12, 16, 24, 32 and 40px.

| Element | Rule |
|---|---|
| Reading column | 680–760px maximum for chat and text-heavy screens |
| Dashboard/card | 480–640px maximum unless a real data table needs more |
| Page gutter | 12–16px on phones; 20–32px on wide screens |
| Card radius | 18–24px |
| Control radius | 10–14px |
| Message bubble | 12–16px internal padding; 6px asymmetric tail corner |
| Touch target | At least 42px; prefer 44px for primary controls |
| Composer | Anchored to bottom, safe-area aware, never hidden below the fold |

Responsive breakpoints:

- Up to 380px: compact header, one-column controls, no horizontal overflow.
- 381–640px: mobile layout; composer and key actions remain visible.
- 641–960px: tablet / narrow desktop; preserve readable text measure.
- Above 960px: center the content column; do not stretch paragraphs across the viewport.
- Short landscape: reduce decorative avatar height before shrinking the composer.

## 4. Component architecture

Keep each page's markup and behavior local, but implement the same visual contract:

1. **Application shell** — header, page title, primary action, content region.
2. **Content surface** — card or conversation log with a clear reading width.
3. **Status component** — explicit text for loading, connected, unavailable, stale, empty and error.
4. **Primary action** — one visually dominant action per screen.
5. **Secondary action** — quiet/outlined treatment; destructive actions are clearly labelled.
6. **Input group** — persistent label or accessible name, helper text, validation state.
7. **Disclosure panel** — collapsed by default for advanced settings and diagnostics.
8. **Footer/navigation** — return path and context, not a second competing header.

Do not create a second design language for the avatar, wallet or chain pages. The avatar may use a luminous treatment, but its highlight colors must come from the same emerald family.

## 5. Interaction states

Every interactive component must define:

- Default
- Hover (where hover exists)
- Keyboard focus-visible
- Pressed / selected
- Disabled
- Loading
- Success / unavailable / error where applicable

A loading state must not pretend an operation succeeded. A missing provider, wallet endpoint or chain reading must be labelled as unavailable, not represented by a fabricated value or a green success badge.

## 6. Accessibility contract

- Use semantic landmarks and a single clear page-level heading.
- Give every form control a persistent label or an accessible name.
- Use `aria-live="polite"` for chat updates and non-urgent status changes.
- Keep keyboard focus visible with a 2px outline and offset.
- Maintain readable contrast; do not encode status by color alone.
- Respect `prefers-reduced-motion`.
- Use safe-area insets for fixed mobile controls.
- Preserve 16px input text on mobile to avoid browser zoom behavior.
- Do not remove native focus without an equivalent replacement.

## 7. Motion and visual effects

- Motion should explain state changes, not decorate idle screens.
- Keep transitions short (roughly 120–200ms) and avoid large movement.
- Avatar animation may remain expressive, but must stop or reduce when the page is hidden or reduced motion is requested.
- Use glow and shadow sparingly; avoid neon outlines around every card.

## 8. Privacy and performance

- Core UI must render without a third-party font, analytics, image or CSS request.
- Keep assets same-origin and local-first.
- Do not put API keys, seed phrases or private data in DOM attributes, URLs, CSS, or persistent browser storage.
- Render untrusted text with `textContent` or an escaped template value; do not concatenate user-controlled strings into HTML.
- Keep the chat composer usable on small screens and do not block the interface with decorative media.

## 9. Review checklist

Before merging a UI change, review it at 360px, 390px, 768px and 1280px widths, plus a short landscape viewport. Check keyboard-only navigation, reduced motion, empty/loading/error states, long Marathi/Hindi text, and zoomed text. Run the relevant page tests and inspect the rendered result; a passing string assertion alone is not a visual review.

A page is considered aligned when its layout, tokens, component states and accessibility behavior follow this contract without changing the product's safety or privacy guarantees.
