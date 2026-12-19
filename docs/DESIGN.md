# Design language: the living lab notebook

ChemStock should look like it belongs in a chemistry department and nowhere
else. Every visual idea comes from the lab: notebook paper, flame tests, the
periodic table, glassware and GHS labels.

## Palette: flame tests

The colours are the flame colours of elements. Components use the tokens in
`desktop/src/styles/base.css`, never raw values.

| Token | Element (flame) | Light | Used for |
|---|---|---|---|
| `--copper` | Copper (blue-green) | `#0E7C74` | primary actions, links, focus |
| `--sodium`, `--sodium-ink` | Sodium (amber) | `#D98E04`, `#8A5A00` | expiring soon (fill, text) |
| `--strontium` | Strontium (crimson) | `#C21F3A` | expired, dangerous conflicts, destructive actions |
| `--potassium` | Potassium (lilac) | `#7B61D1` | review required, information |
| `--barium`, `--barium-ink` | Barium (apple green) | `#4E9A3A`, `#2F6B22` | safe, enough stock (fill, text) |
| `--ink` | | `#1B2238` | text |
| `--paper` | | `#FBF9F4` | page background |

Text colours reach WCAG AA (4.5:1) on white and on paper. Sodium and barium
fills are too light for text; their `-ink` variants are for text.

Light mode is the default and stays truly light: warm paper, white cards, dark
ink. Dark mode ("fume hood at night") is defined in the tokens and will be
switched on from the settings screen.

## Typography

- Vazirmatn (variable) for Persian; IBM Plex Mono for formulas, CAS numbers and
  notebook labels. Both are bundled through npm.
- Never add letter-spacing to Persian text: it breaks the joins between letters.
- Hierarchy comes from weight (300 to 800) and size, not from colour.
- Quantities use Persian digits. Formulas and CAS numbers stay Latin and
  left-to-right, with real subscripts (`formulaParts` turns H2SO4 into H₂SO₄).

## Signature elements

- **Logo**: the caesium tile of the periodic table. Cs stands for ChemStock;
  atomic number 55.
- **Notebook entry header**: every screen opens with a page number and the
  Jalali date, like an entry in a lab notebook. Forms sit on a white
  sheet, like an index card.
- **Millimetre graph paper** as the page background.
- **Flask gauge** (`Flask.svelte`): an Erlenmeyer flask whose liquid level shows
  the amount left, coloured by status. It fills when it appears and its surface
  moves gently.
- **Figure captions** under illustrations and charts ("شکل ۱ — …").
- **Divider tabs** (`AppShell.svelte`): the app's parts are notebook divider
  tabs at the side, each with its flame colour; parts of later steps are dimmed.
- **Element tiles** (`ElementTile.svelte`): every chemical is a periodic-table
  tile, with the CAS number where the atomic number would be, the formula with
  real subscripts, the name and the stock. Dashboard figures use the same tile
  with a two-letter code (Ch, Bt, Ex, Lw, Cf).
- **Storage-group stripe**: the edge of a tile shows the chemical's storage
  group in the colour code of chemical stores: red flammable, yellow oxidizing
  or reactive, white (hatched) corrosive, blue health hazard, green general
  (`storageGroup()` in `lib/chemicals.js`, colours `--store-*`).
- **GHS diamonds** (`GhsPictogram.svelte`): GHS01 to GHS09, in the standard's
  own red, white and black in every theme.
- **Soft lift**: a card that opens something rises a little and grows by 3.5%
  under the pointer, over 0.35 s (`.lift` in `base.css`); no movement when the
  system asks for reduced motion.
- Planned: a "broken bond" line between two bottles that must not be stored
  together, and the 3D warehouse map (step 5).

## Avoid

These make an interface look generic or machine-made: purple-blue gradients,
glassmorphism, a soft drop shadow on every card, pill shapes everywhere, emoji as
icons, generic icon packs, centred hero sections with sparkles, stock
illustrations.

## Interaction and accessibility

- Every input has a visible label. Errors appear next to the form and are
  announced to screen readers (`role="alert"`).
- A visible focus ring on every control; everything works with the keyboard.
- Controls are at least 44 px high.
- Motion is subtle and stops when the system asks for reduced motion.
- Destructive actions ask for confirmation and say what will be lost.
- Empty screens say what will appear there and how to add the first item.
