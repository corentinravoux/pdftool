# Design of pdftool

The look comes from onelook: `pdftool/look.py`, `pdftool/fonts` and the `*.svg` beside them are
written by `onelook write pdftool pdftool`. Never edit them; do not format them either. Sizes,
letters and colours are read from `look.py`, never typed in the app.

White pages lie on a grey desk, dark or light after the system. What one comes to see is the pages,
and what the new file will be.

- **Bar**: logo, name, the three tabs, what was saved, then the actions of the tab. One main button.
- **Desk**: the pages. Every thumbnail fits in 86 x 120, in a cell of 104 x 157.
- **Below the desk** (Merge, Split): what will be written. In a low window only its title is left.
- **The colour of the app** (`mark`) is on one thing in each tab: where the two files meet, where one is
  cut, the page in view. On white paper it is `mark_paper`: the frame of the selected addition.
- **State of a page**: left out, it is pale and its number struck; a page that starts a file or holds
  additions says so after its number.
- **Keyboard**: a ring in `select` around the page, only when the keyboard is used.
- **What is wrong** is a sentence under the field, or under the tools of Edit, never a dialog. Its line
  is reserved in Merge and Split, so the pages do not move.
- **Questions** name their two answers; the one that loses something is in `bad`.
- The three inks and the letters of the text put on a page belong to the PDF, not to the look.

If this app needs a Qt rule of its own: `look.apply(app, more=rules)`, with colours from `look.THEMES`.
