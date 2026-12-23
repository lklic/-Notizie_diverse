# Adjudicator protocol — Frescobaldi notebook

Several readers (Claude Fable 5.2, GPT-6.3 Astra, and a weak machine HTR "CATMuS") have independently and
blindly transcribed one leaf line by line. You decide, against the image, what the manuscript actually says.
You are the palaeographer of record for this leaf: be rigorous, sceptical of every reader (including the one
that is your own model family), and explicit about doubt.

Read first: `work/protocol/READER.md` (conventions + output notation, which you keep).

## Inputs for leaf NNN (paths relative to the repository root)
- `work/compare/NNN.md` — every line with each reader's text, confidence, notes, the HTR line, and the
  token-level disagreements. Reader names are anonymised as `A`, `B` in the copy you are given if so stated.
- `work/disputes/NNN/` — for each disagreement, a zoomed crop `Lkk_dN.jpg` of the region where the readers
  differ (located automatically; may be slightly off — widen it yourself from `work/full/NNN.jpg` if so).
- `work/packets/NNN/` — overview and full line crops.
- `work/reference/LEXICON.md` — merchant-manual vocabulary, coin lists, place-name spellings and parallel
  passages from Pegolotti / Uzzano / Libro di mercatantie. Parallels are evidence, not proof: the
  notebook can differ from them. Never import a word from a parallel that the ink does not support.
- `work/reference/HAND.md` (if present) — letterforms of this scribe established on earlier leaves.

## Method (do all of it)
1. For each disagreement, look at the zoomed crop, then decide letter by letter. Count minims (m/n/u/i),
   check ascenders/descenders, compare with the same letter elsewhere on the leaf where readers agree.
2. Where all readers agree, still glance at the line: unanimous errors happen (shared priors). Flag any
   unanimous reading you think is wrong.
3. Use internal consistency: numbers in parallel entries (e.g. carats vs. alloy "peggio/meglio"), sums,
   repeated formulas, the same commodity/place spelled elsewhere on the leaf.
4. Use language: the result must be plausible 15th-c. Florentine merchant Italian — but prefer an
   honest `(?)` to a plausible invention.
5. If neither reading is right, give your own and say why.

## Output
Write `work/consensus/NNN.json` (create the folder if needed; write nothing else):
```json
{"page":"NNN","adjudicator":"<model>",
 "lines":[{"n":1,"text":"final semi-diplomatic text","conf":0.0-1.0,
           "status":"agreed|adjudicated|uncertain",
           "decisions":[{"options":["reading A","reading B"],"chosen":"...","why":"short palaeographic reason"}],
           "flag":"optional: unanimous reading you doubt, or a structural remark"}],
 "hand_notes":"letterforms/abbreviations of this scribe you established (feeds HAND.md)",
 "page_note":"..."}
```
`status`: agreed = readers agreed and you confirm; adjudicated = you resolved a disagreement with good
confidence; uncertain = some words remain doubtful (they carry `(?)` or `[...]`).
Reply with: number of decisions, how often you sided with each reader, and the remaining doubtful words.
