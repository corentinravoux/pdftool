---
version: 1
slug: "pdftool-app-py"
primary_target: "pdftool/app.py"
related_targets: []
---

# Surface: main window (pdftool/app.py)

Scope: the single window of pdftool (this contract was written for the Merge tab, now pdftool/merge.py; Split and Edit follow it, see DESIGN.md). Mode: Operate. Platform: Linux desktop, PySide6 Qt Widgets (Fusion style, own palette and stylesheet; native file dialogs).

Audience and task: the author, merging two PDFs (long thesis/report parts of 75–85 pages, or short documents with a few swapped pages). Picks pages by clicking thumbnails or typing ranges, then Merge and save. Confirmed additions: summary line, drop a PDF onto a panel, swap button. Must not feel decorative, generic-web, or non-native.

## Direction contract

THESIS: The window is the binding of a thesis: flat black buckram around two white text blocks, and every kept page is gilt-edged in foil gold. It refuses the category's light toolbar with blue selection rings.

OWN-WORLD: Black buckram #17171A ground, cloth #202024 work areas, controls outlined #3A3A40, ink #E9E6DE, muted #8A877F, foil gold #C9A54E used only on kept pages and the one primary action, alert #E5604A for a bad range. Flat colour, no grain, no texture. System UI sans; page ranges in the system monospace; tabular counts.

STORY: The user sees both documents at once, sees at a glance which pages will be written (gold) and which will not (dimmed and struck), corrects by clicking or typing, reads the total in the spine bar, and saves.

FIRST VIEWPORT: Two equal columns, each: header row (file name bold, page count muted, Open… outline button right), cloth grid of page thumbnails (4 across at 1100 px), footer row (Pages field, All, None). A round swap button centred between the columns. A spine bar along the bottom: "82 + 74" muted and tracked, "156 pages" large in gold, gold "Merge and save…" button right. Empty columns show a drop zone ("Drop a PDF here / or use Open…").

FORM: Black buckram thesis binding, candidate 7 of the re-rolled grounded list (steer: simpler and darker), seed:8dcf3a3b73b08d22. Raises kept: nothing labelled twice; gold only where kept or actionable; flat colour, no grain; state restyles a page in place, the grid never reflows; one alert colour for a bad range, inline, never a pop-up. Build note: the gilt edge is drawn as a full 2 px gold frame flush around the page (all edges gilt), not an offset block.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
