# Product

<!-- impeccable:product-schema 1 -->

## Platform

desktop

## Stack

PySide6 Qt Widgets (confirmed 2026-12-15): restyled with a Qt stylesheet and
custom-painted widgets. No web engine. pypdf writes the files; QtPdf renders the
pages; additions are drawn by Qt, on screen and in the PDF, with the same code.

## Users

Mainly the author, a researcher, on Linux (GNOME); the app must
work on Windows too. The public GitHub
repository is where the tool lives, not a product launch.

## Product Purpose

Merge PDFs, split them, and add simple things on their pages: text, a picture, a
signature (objective set by the owner 2026-12-25). Success: the right pages, or
the signed form, saved in under a minute, without opening a PDF editor.

## Operating Context

Both long and short documents are common:

- assembling large parts (thesis or report sections of 75–85 pages, report plus
  annexes), dropping a few pages; typed page ranges matter;
- swapping a few pages in short PDFs (a signed page, a scanned form, a blank
  page); the thumbnails matter.

Launched from the GNOME applications menu, "Open with" on PDFs, or
`pdftool a.pdf b.pdf` in a terminal.

## Capabilities and Constraints

- Three tabs: Merge, Split, Edit. One PDF given at launch is opened in all three.
- Merge: exactly two inputs: the first PDF's selected pages come first, then the
  second's. One side may stay empty (page extraction).
- Page selection by clicking thumbnails or typing 1-based ranges
  (`1-3, 5, 8-`); pages keep document order; the two stay in sync.
- Split: a new file starts at each picked page, or every n pages.
- Edit: additions lie on top of the page; the text of the PDF itself cannot be
  changed. A drawn signature is a picture, not a certificate.
- Output through a native dialog; inputs may be overwritten safely (they are read
  in memory when opened).
- No page reordering, rotation, PDFs that need a password to open, or more than
  two inputs in Merge (not decided, not built).

## Brand Commitments

Name: `pdftool` (lowercase; `mergepdf` until 0.2.0).

## Evidence on Hand

Real test documents on the author's laptop: `~/first_part.pdf` (83 pages),
`~/second_part.pdf` (75 pages). No users, testimonials or metrics.

## Product Principles

1. The selection is the product: what will be written must be visible at a
   glance, for both inputs.
2. Two ways to select, always in sync: clicks for a few pages, typed ranges for
   many.
3. Desktop-native behaviour: native dialogs, keyboard and file-manager entry
   points.
4. Nothing to learn: one window, one action per tab.
