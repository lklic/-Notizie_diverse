# Re-reading the Frescobaldi notebook — pipeline

Goal: the most accurate possible transcription of all leaves, every word located on the image.
Everything here is reproducible from the IIIF tiles in `../iiif/`.

## Stages (per leaf NNN)
| # | Stage | Tool / worker | Output |
|---|---|---|---|
| 0 | Rebuild full-resolution page from IIIF tiles | `tools/stitch.py` | `full/NNN.jpg` (ignored by git) |
| 1 | Baseline line segmentation (kraken 7, blla) + column-aware reading order | `kraken segment -bl`, `tools/crops.py` | `seg/NNN.json`, `packets/NNN/` (overview + per-line crops) |
| 2 | Machine HTR (CATMuS-Medieval, kraken) — a weak but *independent* third reader that also gives character positions | `tools/htr.py` (run on the GPU host's CPUs) | `htr/NNN.json` |
| 3 | Two **blind, independent** readings from line crops: Claude Fable 5.2 and GPT-6.3 Astra | superagents, `protocol/READER.md` | `readings/{fable,astra}/NNN.json` |
| 4 | Word-level alignment, disagreement list, auto-zoomed crop of every disagreement | `tools/compare.py`, `tools/disputes.py`, `tools/anon.py` | `compare/NNN.{json,md,anon.md}`, `disputes/NNN/` |
| 5 | Two **independent adjudications** (Fable, Astra), readers anonymised as R1/R2 so neither favours its own family; evidence: crops, merchant-manual lexicon & parallels | `protocol/ADJUDICATOR.md` | `consensus/{fable,astra}/NNN.json` |
| 6 | Merge: lines where both adjudicators agree are settled; the rest go to a debate file (adjudicators anonymised as A/B) | `tools/merge_consensus.py` | `consensus/merged/NNN.json`, `debate/NNN.md` |
| 7 | Arbiter (alternating model family per leaf) decides the remaining lines | `protocol/ARBITER.md` | `debate/NNN.result.json` → re-run stage 6 |
| 8 | Word boxes: ink-gap detection along each baseline + HTR character cuts as anchors, monotone DP | `tools/wordboxes.py` | (inside stage 9) |
| 9 | Site data: every word with box, certainty (agreed / adjudicated / doubtful) and rival readings | `tools/build_edition.py` | `../data/edition/NNN.json` |

| 10 | Translation, glosses, entities (Opus) from the settled text | `protocol/TRANSLATOR.md` | `translation/NNN.json` |
| 11 | Fold into the site: pages.json, glossary.json, places/routes/commodities | `tools/build_site_data.py` | `../data/*.json` |

Phase 2 — automatic once every leaf is settled (driver gates on it):
| # | Stage | Tool / worker | Output |
|---|---|---|---|
| 12 | Concordance of the whole settled text; rare forms near frequent ones = candidate misreadings | `tools/concordance.py` | `reference/CONCORDANCE.md` |
| 13 | Hand atlas: letterforms, numerals, abbreviations + exemplar crops from agreed words (Fable) | `protocol/HAND.md` | `reference/HAND.md`, `reference/hand/` |
| 14 | Review of each leaf with whole-book knowledge (the model family that did not arbitrate it) | `protocol/REVIEW.md` | `review/NNN.json` |
| 15 | Apply review changes with conf ≥ 0.75; the rest become notes | `tools/apply_review.py` | `final/NNN.json` |

Original ideas list (all now implemented above):
- **Hand atlas** (`reference/HAND.md`): letterforms and abbreviations of this scribe, compiled from the
  adjudicators' `hand_notes`, with example crops of agreed words — fed back to a second reading pass.
- **Notebook concordance**: every place, coin, unit and commodity as spelled across the whole book; outliers
  re-checked (the same word should usually be spelled the same way by the same scribe).
- **Numeric consistency**: coin fineness vs. "meglio/peggio" offsets, ragguagli chains (A→B→C vs A→C).
- **Re-read low-confidence lines** with all accumulated knowledge; translation; entities for explore/map.

## Budget discipline
Driver: `tools/drive.sh` (cron, every 30 min) → `tools/drive.py`. `touch work/PAUSE` stops new submissions.
Limits per day: FABLE_PER_DAY=10, ASTRA_PER_DAY=30, OPUS_PER_DAY=16; ≤3 jobs in flight per family (2 for Opus).
Jobs that end without their output file are retried twice. Log: `work/drive.log`; jobs: `work/jobs.json`.
Readers and adjudicators run through superagents; Fable is used on the Claude seats under the balancer's
weekly caps, Astra on the two Codex accounts. Work goes in small batches (a few leaves at a time) spread
over days; `status.json` records each leaf's stage so any session can resume.

## Model change (2026-12-17)
Astra work was first run on `gpt-6-astra` because the older Codex CLI (0.163) did not list `gpt-6.3-astra`. After the CLI was updated to 0.178, every Astra reading and everything derived from it (both adjudications, debates, merges, translations) was moved to `work/archive/gpt-6-astra/` and redone with `gpt-6.3-astra`. The Fable readings were kept: they were made blind, without seeing the Astra output.
