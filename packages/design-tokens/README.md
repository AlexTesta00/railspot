# RailSpot design tokens

The visual identity "Segnaletica", approved by the Project Owner on 2026-11-30 (D-0073), as design
tokens: colours, type, spacing, radii and sizes
([ADR-0022](../../docs/architecture/adr/0022-visual-identity-and-design-tokens.md)).

- `tokens.json` is the source, in the format of the W3C Design Tokens Community Group (version
  2025.10). It also lists, under `$extensions["org.railspot.contrast"]`, the pairs of colours used
  for text and controls with the WCAG contrast each needs.
- `tokens.css` is generated from it: one custom property per token on `:root`, named `--rs-` and
  the token's path (`--rs-color-night`, `--rs-space-4`). Never edit it by hand.

After changing `tokens.json`, run from the repository root:

```bash
pnpm tokens:generate
```

`pnpm tokens:check` (and the tooling tests) fail when a token leaves the format, when a listed pair
misses its contrast, or when `tokens.css` is out of date. The web application imports
`@railspot/design-tokens/tokens.css`.
