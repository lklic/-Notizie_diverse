# Review protocol — second pass over a settled leaf, with whole-book knowledge

The leaf has a settled transcription (`work/consensus/merged/NNN.json`: per line `text`, `conf`, `status`),
built from two blind readings, two adjudications and an arbiter. Since then, knowledge from the whole notebook
has been gathered: `work/reference/HAND.md` (+ exemplar crops in `work/reference/hand/`), and
`work/reference/CONCORDANCE.md` (how words are spelled across the book; rare forms near frequent ones are listed
as candidate misreadings), plus `work/reference/LEXICON.md` and, if present, `work/translation/NNN.json`
(`reading_doubts` from the translator).

Review, against the image (`work/packets/NNN/`, `work/full/NNN.jpg`):
1. every word marked `(?)` or `[...]`, every line with status `uncertain`/`disputed` or conf < 0.8;
2. every word of this leaf listed in the concordance's candidate-misreadings table;
3. every translator `reading_doubt`;
4. all numerals in tables/lists: check internal arithmetic (sums, fineness vs. meglio/peggio offsets, conversion
   chains) and the scribe's numeral shapes from HAND.md.
Change a reading only when the ink supports the change; you may also remove a `(?)` when the evidence now
settles it, or add one. Notation: `work/protocol/READER.md`.

Write `work/review/NNN.json` and nothing else:
```json
{"page":"NNN","reviewer":"<model>","changes":[{"n":12,"old":"full old line","new":"full new line","conf":0.0-1.0,
  "why":"evidence: letterform / concordance / arithmetic"}],"checked":["what you checked and left as is"],"note":"..."}
```
Reply with the number of changes and the most significant ones.
