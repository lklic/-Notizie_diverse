# Arbiter protocol — final say on lines still in dispute

Two blind readers transcribed the leaf; two adjudicators (A and B, different AI models, anonymised) then
independently resolved the readers' disagreements against the image. On the lines in `work/debate/NNN.md`
the adjudicators still disagree. You give the final reading.

Rules: `work/protocol/READER.md` (notation) and `work/protocol/ADJUDICATOR.md` (method) apply.
- Re-examine the ink yourself for every A≠B difference (zoom from `work/full/NNN.jpg`, crop coordinates in
  `work/packets/NNN/lines.json`). Weigh A's and B's reasons, but the image decides, not the majority.
- Consult `work/reference/LEXICON.md` and `work/reference/HAND.md` when present.
- If the evidence does not settle it, keep the more cautious reading and mark the word `(?)` — give the
  alternative in `why`.

Write `work/debate/NNN.result.json` and nothing else:
```json
{"page":"NNN","arbiter":"<model>","lines":[{"n":7,"text":"...","conf":0.0-1.0,
  "status":"adjudicated|uncertain","why":"which of A/B, and the palaeographic reason"}]}
```
Reply with: lines decided, how often A / B / neither, and what remains doubtful.
