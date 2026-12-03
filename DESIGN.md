# Design

Skill Half-Life is a research tool. Its pages read like a short technical report: plain words, numbers with units, one chart per claim, notes in the margin. This file was written before any code or chart.

## Direction

- **Tufte first.** Thin lines, no boxes around charts, hairline grids only, direct labels on the data instead of legends, small multiples when comparing groups.
- **NASA report second.** Numbered sections, a figure number and a one-line caption under every figure, units on every axis, a plain "Limits" paragraph next to every result.
- **Margin notes by hand.** Short notes and chart annotations are written in Prafull's hand with Ductus and placed in the margin or on the chart. Only rendered images are committed. The handwriting samples and the style profile stay private.
- **No claims.** No title says a wallet "works". Titles say what was measured. A result with no predictive power is drawn as plainly as one that has some.

## Avoid

- More than one accent colour. No multi-hue gradients, glows, shadows or neon.
- Emoji, generic card grids, vague taglines.
- Inter, Roboto, Space Grotesk or Geist as the reading face.
- Rainbow lines. Groups are grey, the focal line is the accent.
- Diagrams over 9 nodes, diagonal connectors, raw Mermaid renders.
- Em dashes and filler phrases in any text.

## Type

Two families only.

| Role | Family | Sizes |
| --- | --- | --- |
| Titles, figure captions | Source Serif 4 (local fallback Source Serif Pro, Georgia), 600 and italic | 28, 20, 16 px |
| Body, tables, axis labels, code | IBM Plex Sans 400/500, tabular figures | 12, 14, 16 px |

Type scale: 12, 14, 16, 20, 28, 44. Spacing scale: 4, 8, 16, 24, 40, 64 px. Diagram geometry sits on a 4 px grid.

## Colour

| Token | Light | Dark | Job |
| --- | --- | --- | --- |
| paper | `#F6F2EA` | `#141311` | Ground |
| ink | `#1B1A18` | `#EFEAE0` | Text, lines |
| muted | `#5D5A53` | `#A9A398` | Secondary text, grey groups |
| rule | `#D2CBBC` | `#3A3731` | Hairlines |
| accent | `#A3123A` | `#E2486E` | The focal line or node, one or two per figure |

Every figure ships as a light and a dark SVG, chosen with `<picture>` in the README.

## Handwriting

Notes are rendered by `scripts/hand_notes.py` from `scripts/phrases.json`. Ink is blue-black on light and a pale blue on dark, because the accent is reserved for data. Each image is checked by eye; a note that renders badly is reworded or re-seeded, never kept.

## Figures

1. Architecture: raw fills to windows, rules, lock, score (at most 9 nodes, right angles).
2. Blind-test timeline: three windows, the lock marker, the scoring window.
3. Rank persistence curve per group, with the half-life marked.
4. Lost-charm fade: median cumulative net PnL of flagged wallets by day against a matched control.
5. One-hit wonder: share of net PnL from the best trade, flagged against not flagged.
6. Blind-test scorecard: each test as an observed value against a random-flag band.
