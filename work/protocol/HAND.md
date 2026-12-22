# Hand-atlas protocol (run once, when most leaves have a settled consensus; use every leaf in work/consensus/merged/)

Goal: a reference sheet of this scribe's letterforms, abbreviations and numerals, so that a final review pass
reads every doubtful word with knowledge gathered from the whole book.

Inputs: `work/consensus/{fable,astra}/*.json` (field `hand_notes`, and `decisions[].why`, which are full of
palaeographic observations), `work/consensus/merged/*.json`, `data/edition/*.json` (every word with its image box
`b` = [x0,y0,x1,y1] in the coordinates of `work/full/NNN.jpg`, and status `s`; prefer words with `s == "agreed"`),
`work/reference/CONCORDANCE.md`.

Produce:
1. `work/reference/hand/` — exemplar crops (PNG/JPG, ≤ 600 px wide) cut from `work/full/NNN.jpg` with the word
   boxes: for each letter or sign that causes confusion (e.g. v/b, looped initial v/u, long s vs f, c vs t, minims
   m/n/u/i, 2 vs 3, 1/2 sign, ff/f initial, p(er) / p(ro) / ch(e) abbreviations, s/lb/d money signs, ° unit
   signs, z/ç, gh/ch) 3–6 examples from agreed words, named `<sign>_<leaf>_<line>_<word>.jpg`.
2. `work/reference/HAND.md` — a structured description: for each sign, how this scribe makes it, what it is
   confused with and how to tell them apart, with the exemplar file names; numerals and fractions; the system of
   abbreviations; recurring spellings (from the concordance); a list of "established readings" for recurring
   doubtful words, with the evidence.
Write only inside `work/reference/`. Reply with a summary of the most useful distinctions you found.
