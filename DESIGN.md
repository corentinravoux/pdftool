---
name: pdftool
description: PDFs bound, cut and signed; what will be written is gilt.
colors:
  buckram: "#0F0F0F"
  cloth: "#1A1A1A"
  rule: "#383838"
  line: "#4C4C4C"
  hover: "#666666"
  ink: "#F0EFEC"
  muted: "#A5A49F"
  disabled: "#7C7C79"
  foil-gold: "#C9A54E"
  foil-gold-light: "#D7B866"
  foil-gold-dark: "#B08F3F"
  alert: "#FF7A6E"
  page-white: "#FFFFFF"
typography:
  total:
    fontFamily: "Barlow, then the system UI font"
    fontSize: "22px"
    fontWeight: 600
    fontFeature: "tnum"
  title:
    fontFamily: "Barlow, then the system UI font"
    fontSize: "system size + 1pt"
    fontWeight: 600
  body:
    fontFamily: "Barlow, then the system UI font"
    fontSize: "system size"
    fontWeight: 400
  counts:
    fontFamily: "Barlow, then the system UI font"
    fontSize: "system size"
    fontWeight: 400
    letterSpacing: "1px"
    fontFeature: "tnum"
  page-number:
    fontFamily: "Barlow, then the system UI font"
    fontSize: "system size"
    fontWeight: 400
    fontFeature: "tnum"
  range:
    fontFamily: "system fixed font"
    fontSize: "system size"
    fontWeight: 400
rounded:
  list: "4px"
  control: "5px"
  round: "17px"
spacing:
  xs: "8px"
  sm: "10px"
  md: "12px"
  lg: "14px"
  xl: "16px"
  edge: "20px"
  rail: "52px"
components:
  button:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "5px 12px"
  button-hover:
    backgroundColor: "{colors.cloth}"
  button-pressed:
    backgroundColor: "{colors.rule}"
  button-disabled:
    textColor: "{colors.disabled}"
  button-primary:
    backgroundColor: "{colors.foil-gold}"
    textColor: "{colors.buckram}"
    rounded: "{rounded.control}"
    padding: "0 24px"
    height: "38px"
  button-primary-hover:
    backgroundColor: "{colors.foil-gold-light}"
  button-primary-pressed:
    backgroundColor: "{colors.foil-gold-dark}"
  button-primary-disabled:
    backgroundColor: "{colors.line}"
    textColor: "{colors.muted}"
  button-swap:
    backgroundColor: "transparent"
    rounded: "{rounded.round}"
    size: "34px"
  input-range:
    backgroundColor: "{colors.cloth}"
    textColor: "{colors.ink}"
    typography: "{typography.range}"
    rounded: "{rounded.control}"
    padding: "5px 8px"
  page-grid:
    backgroundColor: "{colors.cloth}"
    rounded: "{rounded.list}"
  page-cell:
    width: "112px"
    height: "176px"
  page-box:
    width: "96px"
    height: "136px"
  tab:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    padding: "5px 1px"
  tab-current:
    textColor: "{colors.ink}"
  ink-swatch:
    rounded: "11px"
    size: "22px"
  spine-bar:
    backgroundColor: "{colors.buckram}"
    height: "66px"
    padding: "12px 20px 12px 22px"
  tooltip:
    backgroundColor: "{colors.cloth}"
    textColor: "{colors.ink}"
    padding: "4px 6px"
---

# Design System: pdftool

## Overview

**Creative North Star: "The Thesis Binding"**

The window is the binding of a thesis: flat black buckram around two white text blocks, and every kept page is gilt-edged in foil gold. The rendered pages are the only light objects on screen; everything else is near-black cloth in three close values, so the eye goes straight to the documents and to the gold that says which pages will be written. It refuses the category's light toolbar with blue selection rings.

Density is that of a working desktop tool, not a showcase: one window, three text tabs (Merge, Split, Edit), and in each the pages, one row of tools under them, and a single spine bar along the bottom carrying the total and the one primary action. Merge has two equal columns of thumbnails around a narrow rail for the swap button. Colour is flat, with no grain, texture, gradient or shadow. The system stays native: Qt Fusion style under its own palette, Barlow, native file dialogs.

State is shown by restyling a page in place (gilt frame or dimmed and struck), never by reflowing the grid. A bad range is reported inline in one alert colour, on a line reserved under the field.

**Key Characteristics:**
- Near-black buckram ground with cloth work areas; white pages are the brightest surface.
- Foil gold reserved for kept pages, their page numbers, the page total and the one primary action.
- Outlined, transparent secondary controls; one filled gold button per window.
- Flat colour throughout: depth comes from three close dark values, never from shadows.
- Tabular figures wherever a number can change.

## Colors

A neutral near-black ladder, shared with the other apps, carrying one warm metal and one warm alert.

### Primary
- **Foil Gold** (foil-gold): the gilt frame around each kept page, the kept page's number, the page total in the spine bar, the fill of the "Merge and save…" button, and the drop-target outline of a grid while a PDF is dragged over it. Lighter **Foil Gold Light** (foil-gold-light) is the primary button's hover; **Foil Gold Dark** (foil-gold-dark) its pressed state.

### Tertiary
- **Alert Vermilion** (alert): the outline of a page-range field holding a bad range and the message on the reserved line under it, which also carries "Cannot read <name>" for a file that fails to load (that message leaves the range outline alone). Nothing else.

### Neutral
- **Black Buckram** (buckram): the window ground, the spine bar, and the text on the gold button.
- **Cloth** (cloth): page grids, text fields, tooltips, and the hover fill of outline buttons.
- **Rule** (rule): the spine bar's top separator, pressed fill, and disabled outlines.
- **Line** (line): resting outline of every control and the scrollbar handle; fill of the disabled primary button.
- **Hover Slate** (hover): hover outline of controls and pages, scrollbar handle hover, text selection.
- **Bone Ink** (ink): all primary text, the swap arrows, the strike line across a dropped page.
- **Muted Ink** (muted): page counts, secondary labels, empty titles, dropped page numbers, keyboard focus outlines.
- **Disabled Ink** (disabled): text of disabled controls.
- **Page White** (page-white): the paper under every rendered thumbnail.

### Named Rules
**The Gilt Rule.** Foil gold means "this will be written" or "write it now". It marks kept pages, the start of each file of a split, pages with additions and the selected addition, their numbers, the total, the primary action and an active drop target; no decorative gold anywhere else.

**The One Alert Rule.** A single alert colour, shown inline on the reserved line under the field that caused it. Bad input never opens a dialog.

## Typography

**Body Font:** Barlow at the system size, bundled in `pdftool/fonts` (the system UI font draws the signs it lacks)
**Label/Mono Font:** system fixed font (`QFontDatabase.FixedFont`), for the page-range fields only

**Character:** a plain sans that lets the documents speak; the fixed face makes typed ranges read as data.

### Hierarchy
- **Total** (600, 22px, tabular figures): the page total in the spine bar ("156 pages"), in foil gold; muted when nothing is kept or while any loaded panel holds a rejected range.
- **Title** (600, system size + 1pt): the file name heading each column; muted when the column is empty and shows its role ("First PDF").
- **Body** (400, system size): labels, buttons, status text.
- **Counts** (400, system size, 1px tracking, tabular figures, muted): the per-file breakdown "82 + 74" beside the total.
- **Page Number** (400, system size, tabular figures): under each thumbnail, gold when kept, muted when dropped.
- **Range** (400, system fixed font): the page-range fields.
- **Drop Prompt** (system size x1.15 in ink, then system size in muted): the two-line empty-grid prompt.

### Named Rules
**The Steady Count Rule.** Every number that changes as pages are picked uses tabular figures (`tnum`), so counts never jitter.

## Layout

A fixed three-band window: the column row fills the height, the spine bar (66px) sits along the bottom under a 1px rule. The column row has 20px side margins and holds two equal-stretch panels around a 52px rail, with the 34px round swap button centred in it.

Each panel stacks a header row (margins 2/16/0/12, spacing 10: bold title, muted page count, stretch, "Open…"), the cloth page grid, a footer row (margins 2/12/0/2, spacing 8: "Pages" label, the range field stretched, "All", "None"), then an 18px message line that is always reserved, even when empty, and 4px of bottom space. The spine bar uses margins 22/12/20/12 and spacing 14: counts, total, stretch, status, primary button.

The grid is a static icon-mode list of 112 x 176 cells; each page is scaled to fit a 96 x 136 box, 10px from the cell top, with its number 8px below the box. Columns are recomputed on resize and the spare width goes to the left margin so the columns sit centred; 14px stays free on the right for the scrollbar, 12px above the first row. Four columns per side at the default 1100 x 700 window; minimum window 760 x 520.

**The Still Grid Rule.** Selection changes only restyle a page; cell size, position and order never change.

## Elevation & Depth

Flat. No shadows anywhere. Depth is tonal: buckram ground, cloth wells for the grids and fields one step lighter, white pages the brightest layer. Separation between the column area and the spine bar is a single 1px rule-coloured line.

**The Flat Cloth Rule.** No shadows, grain, texture or gradients; layers differ only by flat value.

## Shapes

Gently softened rectangles: controls and fields at 5px radius, the grid wells at 4px, scrollbar handle 4px. The swap button is the one circle (34px, 17px radius). Pages keep sharp corners and their true aspect ratio; the gilt frame is a 2px gold rectangle drawn flush around the page on all four edges, and the hover/focus ring is a 1px square outline 5.5px outside the page.

## Components

### Buttons
- **Shape:** softly rounded (5px), 1px outline.
- **Secondary (Open…, All, None):** transparent with a line outline and ink text, padding 5px 12px. Hover fills cloth and lightens the outline to hover slate; pressed fills rule; keyboard focus turns the outline muted; disabled uses disabled ink on a rule outline. Tab-focus only, so clicks never leave a focus ring.
- **Primary (Merge and save…):** the only filled button: foil gold with buckram text, bold, 38px tall, 0 24px padding. Hover goes to foil gold light, pressed to foil gold dark, focus outline in ink; disabled (nothing kept) is a line-coloured fill with muted text.
- **Swap:** a 34px circle with the secondary outline treatment and a painted 18px icon of two opposed arrows in ink (1.5px round-capped strokes).

### Inputs / Fields
- **Style:** cloth fill, line outline, 5px radius, padding 5px 8px, system fixed font, placeholder "e.g. 1-3, 5, 8-" in muted.
- **Focus:** outline turns muted.
- **Error:** outline turns alert; the message appears in alert text on the reserved 18px line under the footer row (so the grid never moves) and clears on the next keystroke. While any range is rejected, the total goes muted and Merge is disabled; Merge first applies any typed but unconfirmed range.
- **Disabled:** disabled-ink text, rule outline (empty column).

### Page Grid
- **Well:** cloth fill, 4px radius, cloth border; the border turns foil gold while a PDF is dragged over the panel.
- **Empty:** a centred two-line prompt, "Drop a PDF here" in ink, "or use Open…" in muted.
- **Scrollbar:** 10px, transparent track, line handle (4px radius, min 32px), hover slate on hover, no arrows.

### Page Thumbnail (signature)
- **Kept:** the page at full opacity, framed by a 2px foil-gold rectangle flush on all edges; its number in gold below.
- **Dropped:** the page at 30% opacity, struck by a single 1px ink diagonal from bottom-left to top-right at 80% opacity; its number in muted.
- **Hover / Focus:** a 1px square outline 5.5px outside the page, hover slate for hover, muted for keyboard focus.
- **Loading:** a white blank of the page's true size, filled in progressively as pages render.

### Tabs
- Three words at the top left, 22px apart, without icons: muted, ink on hover, ink with a 2px ink underline for the current one. Never gold: a tab is not something that gets written. Ctrl+1, 2, 3.

### Split Slab (signature)
- The pages of one future file lie on one continuous slab (line colour, 5px corners at its two ends only) that runs over the rows; 8px of cloth separate two files. The first page carries a 2px gold bar at its left and "File 2 · 5" in gold; the other numbers are ink. Hover shows a muted bar where the cut would be.

### Edit View (signature)
- A one-column strip of thumbnails (gilt when something was added, ink outline for the current page) beside the pages themselves, one under the other on cloth.
- **Addition:** a 1.5px gold frame when selected; pictures and signatures have an 8pt gold square at the bottom right to resize them. Nothing around it otherwise: it looks as it will be printed.
- **Ink swatches:** 22px circles (black, blue, red); the current one has an ink outline.

### Spine Bar (signature)
- 66px band on buckram under a 1px rule: muted tracked counts ("82 + 74"), the 22px gold total, a muted status line after saving, and the primary button at the right. With no file loaded it reads "Open or drop two PDFs". The total turns muted and the primary button disables when nothing is kept or any loaded range is rejected.

### Tooltip
- Cloth fill, ink text, 1px line outline, padding 4px 6px; used for full file paths and the swap button.

## Do's and Don'ts

### Do:
- **Do** keep foil gold (foil-gold) to kept pages, their numbers, the total, the one primary action and an active drop target.
- **Do** show page state in place: 2px gilt frame when kept, 30% opacity plus an ink diagonal when dropped, never a reflow.
- **Do** use tabular figures for every count and page number.
- **Do** report a bad range inline on the reserved 18px line under its field, outline and text in alert (alert), and block Merge until it is fixed.
- **Do** keep secondary controls transparent and outlined (line, 5px radius); one filled button per window.
- **Do** use Barlow and native file dialogs; the system fixed font only for page ranges.

### Don't:
- **Don't** add shadows, grain, texture or gradients; depth is flat value steps of buckram, cloth and rule.
- **Don't** use blue or any other accent for selection; the selection colour is foil gold.
- **Don't** fill a second button in gold or use gold as decoration.
- **Don't** show bad input in a dialog.
- **Don't** label the same thing twice (the column title is the file name; the count beside it is the only metadata).
