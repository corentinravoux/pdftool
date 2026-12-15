# Product

<!-- impeccable:product-schema 1 -->

## Platform

desktop

## Stack

PySide6 Qt Widgets (confirmed 2026-12-15): restyled with a Qt stylesheet and
custom-painted widgets. No web engine. pypdf writes the merged file; QtPdf
renders page thumbnails.

## Users

Mainly the author, a researcher, on a Linux laptop (GNOME). The public GitHub
repository is where the tool lives, not a product launch.

## Product Purpose

Merge two PDFs into one, keeping only the pages picked from each. Success: the
right pages, in the right order, saved in under a minute, without opening a PDF
editor.

## Operating Context

Both long and short documents are common:

- assembling large parts (thesis or report sections of 75–85 pages, report plus
  annexes), dropping a few pages; typed page ranges matter;
- swapping a few pages in short PDFs (a signed page, a scanned form, a blank
  page); the thumbnails matter.

Launched from the GNOME applications menu, "Open with" on PDFs, or
`mergepdf a.pdf b.pdf` in a terminal.

## Capabilities and Constraints

- Exactly two inputs: the first PDF's selected pages come first, then the
  second's. One side may stay empty (page extraction).
- Page selection by clicking thumbnails or typing 1-based ranges
  (`1-3, 5, 8-`); pages keep document order; the two stay in sync.
- Output through a native save dialog; inputs may be overwritten safely.
- No page reordering, rotation, password-protected PDFs or more than two
  inputs (not decided, not built).

## Brand Commitments

Name: `mergepdf` (lowercase).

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
4. Nothing to learn: one window, one action.
