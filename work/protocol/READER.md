# Reader protocol — Frescobaldi notebook ("Notizie diverse", Florence c.1417–1429)

You are one of several independent readers producing a line-by-line transcription of one leaf of a
Florentine merchant's notebook (Stoldo di Leonardo Frescobaldi; Harvard Library 32044103438974).
Language: early-15th-c. Florentine vernacular in a *mercantesca* hand, full of merchant vocabulary
(commodities, weights, measures, coins, exchange rates "ragguagli" between marketplaces). Your reading is
compared word by word with other readers (other AI models and an HTR engine); disagreements are later
adjudicated against the image. **Accuracy matters more than completeness: an honest `(?)` is worth more
than a fluent guess.**

## What you get (all paths relative to the repository root)
- `work/packets/NNN/overview.jpg` — the whole leaf with every text line boxed and numbered (reading order).
- `work/packets/NNN/LKK.jpg` — full-resolution crop of line KK (some context above/below; a thin red rule is
  drawn just under the target line's baseline). Read the line the red rule belongs to.
- `work/packets/NNN/lines.json` — box coordinates; `fragment: true` marks small pieces (folio numbers,
  initials, a number split off from its line, a marginal mark).
- `work/full/NNN.jpg` — the full-resolution leaf, if you need more context (large: crop it, don't view it whole).
You may crop/zoom/enhance images yourself (e.g. Python PIL) to inspect a difficult word: please do so
for every word you are unsure of before giving up on it.

## Conventions of this scribe (help, not gospel — trust the image)
- Velar spelling: `ch`/`gh` before a/o/u as well (chosa, chome, ghrosso, chotone, champagnia).
- Long s (ſ) — transcribe as plain `s`. `ß`-like sign or `s` with stroke after a number = soldi → `s`.
  `lb`/`lib` with stroke = lire (money) or libbre (weight) → write `lb`. Denari → `d`. Fiorini → `f` or `fl`
  as written (expanded: `fi(orini)`). Once = `o(nce)`, charati (carats), marchi, cantare, rotoli, cholli,
  balle, pezze, braccia, channe, salme, staia, moggia, some, sacca, etc.
- Abbreviations: transcribe letters you see; put expanded letters in round brackets: `p(er)`, `ch(e)`,
  `q(ue)sto`, `m(er)chatantia`, `chon(n)o`. The p-with-stroke (ꝑ) = `p(er)`, p with loop = `p(ro)`.
  Tironian et / `e` with stroke = `e`.
- Numbers: Arabic and Roman both occur; write as written (Arabic as digits, Roman in lowercase `xij`).
  Fractions as `1/2`, `1/4`, `3/4`, `7/8`, etc. Numerals are the most valuable data: check them twice.
- Paragraph marks / crosses / `+` at line start: write `+`. A large looping initial is still a letter
  (e.g. the `ff`/`f` opening many coin entries = `f(iorini)` — read carefully whether it's `f` or `ff`).
- Struck-through text: `[del: ...]`. Interlinear insertion: `\...\`. Blank gap: ` … ` nothing needed.

## Uncertainty marking (strict)
- A word you are fairly but not fully sure of: append `(?)`, e.g. `matassine(?)`.
- A word you cannot read: `[...]` (one per word), or partial `ch[...]` / `[..]ato`.
- Never silently normalise or "fix" the scribe's spelling. Never complete a word from what the sentence
  "should" say without marking `(?)`.

## Output
Write a JSON file to the path you are told (and nothing else in the repository), shaped as:
```json
{"page": "NNN", "reader": "<your model name>",
 "lines": [ {"n": 1, "text": "semi-diplomatic text of line 1", "conf": 0.0-1.0,
             "note": "optional: what is hard here, alternative readings 'X or Y'"} , ... ],
 "page_note": "layout, hand, anything structural (columns, tables, later hands)",
 "letterforms": "optional: letter shapes you identified in this hand that helped (e.g. 'final -i drops below line')"}
```
One entry per numbered box, in numeric order, even if empty (`"text": ""`, note "no text / bleed-through").
If a box contains two lines or a line is split over two boxes, say so in `note`. Then reply with a short
summary: how many lines, mean confidence, the 3 hardest spots.
