# Translator protocol — from settled transcription to English, glosses and data

Input: `work/consensus/merged/NNN.json` — the settled, line-by-line semi-diplomatic transcription of one leaf of
Stoldo di Leonardo Frescobaldi's merchant notebook (Florence, c.1417–1429). Notation: `(...)` = expanded
abbreviation, `(?)` = doubtful word, `[...]` = illegible, `\...\` interlinear, `[del: ...]` deleted.
A line with `"status": "disputed"` carries two candidates (`text`, `alt`): translate `text`, note the alternative.
Also available: `work/packets/NNN/overview.jpg` (page layout), `work/reference/LEXICON.md` (merchant vocabulary,
coins, measures, places with modern equivalents; Pegolotti parallels).

Do NOT change the transcription. If you believe a reading is wrong, say so in `reading_doubts` — do not fix it.

## Output: `work/translation/NNN.json`
```json
{"page":"NNN",
 "topic":"short English title of the leaf (≤ 70 chars)",
 "section":"one of: front-matter, wool-gazetteer, spice-gazetteer, ragguagli, cloth-dye, coinage-assay, metrology-cambio, regional-survey, fairs-usances, statute, maritime-galley, blank-binding, other",
 "layout_note":"one or two sentences: hand(s), columns, headings, blank areas",
 "interpretive_note":"3–6 sentences for a general reader: what this leaf records, why it mattered to a Florentine merchant, anything notable (e.g. internal arithmetic, dates, ships)",
 "lines":[{"n":1,"en":"faithful English of line 1, keeping numbers/units exactly; doubtful words as in source with (?)"}],
 "glossary":[{"form":"matassine","lemma":"matassina","en":"small skein (of thread)","kind":"unit|commodity|coin|place|term"}],
 "entities":{
   "places":[{"original":"as written","normalized":"standard Italian","modern":"English/modern name","role":"market|origin|destination|mentioned"}],
   "commodities":[{"original":"as written","english":"...","category":"spice|wool|cloth|silk|dye|metal|coin|foodstuff|hide-leather|other"}],
   "measures":[{"original":"as written","type":"weight|length|volume|count|money"}],
   "currencies":[{"original":"as written","normalized":"..."}],
   "conversions":[{"from":"modern place","to":"modern place","what":"what is being converted","value":"as written","line":7}],
   "dates":[{"original":"...","iso":"1419-12 or null"}],
   "quality_terms":["..."]},
 "reading_doubts":[{"n":6,"word":"vo(?)","comment":"sense suggests ..."}]}
```
Translate every line in its own entry (fragments such as a folio number or a detached initial: `"en": ""`).
The English must stay close to the line so a reader can hold source and translation side by side; use
`[…]` where the source is illegible. `glossary`: every trade term, unit, coin, commodity and place form on the
leaf (one entry per distinct written form). Write the file and nothing else; reply with a 3-line summary.
