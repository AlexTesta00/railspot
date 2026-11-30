# ADR-0022: Visual identity and design tokens

- Status: Accepted (the identity and the fonts are the Project Owner's decisions D-0073 and D-0074;
  the token format and its checks are adopted by the coding agent)
- Date: 2026-11-30

## Context

The web application used provisional neutral styles (D-0054). The Project Owner asked to design the
application before deploying it (D-0071) and chose a design system made for RailSpot (D-0072).
Claude Design proposed three directions on a design canvas
(<https://claude.ai/artifact/God9ci73g6T65iFF9CcBjG>, private to the Project Owner), each with its
palette and contrasts, type, wordmark and the train and connection screens on real scheduled data.
The Project Owner chose the direction "Segnaletica" and approved fonts under an open licence served
by RailSpot itself.

## Decision

- **Identity.** Blu notte (`#0B2545`) and giallo segnale (`#FFC629`) are the brand colours; blu
  azione (`#1F5FBF`) marks actions; inchiostro (`#14213D`) text sits on nebbia (`#F4F6F9`) and white.
  Text and headings use Atkinson Hyperlegible Next, designed for readers with low vision; times,
  train numbers and distances use Atkinson Hyperlegible Mono. The wordmark "RailSpot" comes with a
  mark: a spot on a rail, on a yellow tile. Platform sectors appear as letters on yellow tiles.
- **States are never told by colour alone.** "Ci sta", "dipende", "troppo stretta" and "non noto"
  each have a label and an icon; their colours also differ in lightness, blue and orange rather
  than green and red.
- **Uncertainty is drawn as ranges.** Where a coach may be is hatched, where it certainly is is
  solid; a margin is a bar that shows where zero lies. No single point stands for a range.
- **Independence.** RailSpot uses no colour, lettering or logo of a railway or station operator.
- **Tokens.** `packages/design-tokens/tokens.json` holds the values in the format of the W3C Design
  Tokens Community Group (version 2025.10). `pnpm tokens:generate` writes the CSS custom properties
  (`tokens.css`); a check, also run by the tooling tests, refuses a token outside the format, a
  listed pair of colours below its WCAG 2.2 contrast (4.5 for text, 3 for large text and the parts
  of controls) and a CSS file out of date. Property tests cover the contrast formula.
- **Fonts.** Served by RailSpot from the Fontsource packages (SIL Open Font Licence 1.1), so the
  Content Security Policy stays `font-src 'self'`; their licence ships in the third-party notices.

## Consequences

- The web application replaces the neutral style; the canvas is the reference for the look and the
  tokens for every value.
- Another client, such as a mobile application, can read the same `tokens.json`.
- A change of colour, type or spacing goes through the tokens and their contrast check.

## Alternatives considered

- **Directions "Banchina" and "Tabellone"**, on the same canvas: calmer, or dark and nocturnal; the
  second needed a light variant for daylight.
- **System fonts**: no new licence, but less character and less legibility than Atkinson
  Hyperlegible.
- **A token build tool such as Style Dictionary**: several dependencies for a single platform; the
  check and the generator are a small tested module of the repository's tooling.
- **The draft format of the tokens with string values**: read by more tools today, but replaced by
  the stable version of the format.
