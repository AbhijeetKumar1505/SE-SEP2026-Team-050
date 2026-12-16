# Design system (SCRUM-188)

The web app's look, from December 2026. It is built on React Bootstrap: `src/styles/` maps Bootstrap's variables onto the tokens below, so every page and utility class follows them, and a few components add the interactions.

## The idea: a conversation

The platform exists to start a conversation between a student and a graduate a few years ahead. The mark is two speech bubbles: apricot for the student, sky for the mentor. Each bubble has one square corner, the side it speaks from. The homepage's hero repeats the idea: a photo shaped like a speech bubble, a student's problem, and a mentor's next step.

## Colour

The brief's three colours carry the identity. The pastels are never used for text on white; deeper tones of the same hues do that job, and every text pairing meets WCAG AA.

| Token | Hex | Use |
|---|---|---|
| Sky | `#8db9f0` | Primary buttons and the active navigation pill, always with ink text (7.8:1) |
| Mist | `#e9e8f8` | The page behind the white panels |
| Apricot | `#f5b69e` | Warm accents: the confirmation pulse, counts, the student's side of the mark |
| Ink | `#18233a` | Text and headings |
| Deep sky | `#275a96` | Links, focus rings and icons on white (7.0:1) |
| Muted ink | `#59627c` | Secondary text: 6.1:1 on white, 5.0:1 on mist |

The full set, with tints and the status colours (success, warning, danger), is in [`src/styles/tokens.css`](src/styles/tokens.css). Charts use deep sky against deep apricot, a blue and orange pair that stays distinct for colour-blind readers.

## Type

- **Lexend** for headings and figures, slightly tightened.
- **Atkinson Hyperlegible Next** for everything people read.

Both were designed for legibility, which suits a platform for learners. Both are bundled from npm (`@fontsource-variable/*`), so no font is fetched from another site.

## Shape

The radius follows the hierarchy, so a panel, a control and a chip never look alike:
- **Panels:** 20 px;
- **Insets inside a panel:** 14 px;
- **Controls:** 12 px;
- **Chips and the navigation pill:** fully round.

Shadows are low and tinted lavender.

## Motion

Motion only ever answers something the person did and shows what changed. The single exception is the homepage hero, which uncovers once when the page opens. With the browser's "reduce motion" setting on, all of it stops (`src/styles/base.css`).

| Interaction | Where | Code |
|---|---|---|
| Tap pill glide | The role navigation and Settings' tabs: one pill slides to the chosen item | `useGlide`, `PillNav`, `GlideTabs` |
| Button to progress | Every submit and save, the AI buttons and Assign. The button fills like a progress bar at once, then shows a tick and pulses | `ProgressButton` (also inside `FormModal`) |
| Pulse to confirm | A next step that was just added or ticked, and every finished progress button | `.pulse-confirm`, `usePulse` |
| Cross-fade icons with blur | The bell when something new arrives, show and hide password, copy to copied, a suggested tag being added | `SwapIcon` |
| Reveal with mask | The homepage hero, and AI answers (fit notes, suggested steps, the coach, the feedback summary) as they arrive | `.reveal-mask` |
| Stage the focus | Dialogs and side panels: the page behind dims, blurs and steps back slightly | `.modal-backdrop`, `.app-shell` |
| Skeleton handoff | While data loads, grey shapes in the page's layout appear at once; the content then clears from a soft blur | `Loading`, `.skeleton` |

## Usability rules

- **Fitts's law:** no control is smaller than 44 px (`--target`), and icon-only buttons keep a 40 px target (`.btn-icon`). Primary actions are large and sit at the end of the reading path. Buttons never shrink in a crowded row; the row wraps instead.
- **Doherty threshold:** every action answers within 0.4 seconds, with a progress button or a skeleton.
  - Each page's code loads only when it is first opened, so the first screen loads less.
  - The charts library loads only for programme insights.
- **Accessibility:**
  - Keyboard focus is always visible, and the first Tab offers "Skip to content".
  - Read-only checklists stay readable.
  - Every text colour pairing meets WCAG AA.
- **Empty states** say what is missing and what to do next, with a small drawing (`EmptyState`).
- **Phones:**
  - The app header keeps only the mark, and the navigation scrolls sideways under it.
  - Headers and panel actions wrap.
  - No page scrolls sideways.

## Photos

The homepage's three photos are in the public domain (CC0), from rawpixel through Openverse. [`src/assets/home/CREDITS.md`](src/assets/home/CREDITS.md) lists their sources. They are WebP files at 1024 and 640 pixels wide, so phones load the smaller ones.

## Adding to it

- **Colours:** use the tokens, never a new hex value.
- **New pages:** use `Section` for panels, `ProgressButton` for anything that saves, and `EmptyState` for empty lists.
- **New motion:** add it only in answer to an action, and check it with reduced motion on.
