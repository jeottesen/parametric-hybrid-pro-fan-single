---
name: writing-docs
description: Use when writing or editing the technical docs in this repo (docs/single-duct/FINDINGS_0.1.0.md and BUILDER_WALKTHROUGH.md, docs/search/WALKTHROUGH.md, docs/GLOSSARY.md, READMEs, design reports under designs/, PR descriptions), when explaining the duct, its results or its limits in prose, or when shortening, restructuring or fact-checking such a doc. Not for docs/HISTORY.md, which is the owner's personal narrative with its own brief.
---

# Writing docs for this repo

## Audience and story
- The reader is a scientifically minded hobbyist who knows a few CAD words (sketch, loft, fillet) but not this project. They want what was built, what it achieved, what held it back and what comes next. Not which script ran which test.
- The story: a hobby print-cooling duct (BigBox Hybrid printhead, one E3D V6 nozzle, a 4020 blower). v0 is the first attempt, a minimum viable product by someone who is not a CAD designer. In simulation it beats the stock duct and the semicircular alternative in the airflow comparison; no duct has been printed and tested yet, so never claim it works. The analysis then found its limits (aim, folds, a mouth that cannot face left). v1 will be built more rigorously with those limits in mind.
- Tone: plain, confident, honest. State flaws as facts, without apology, drama or hype. Report outcomes as they are: a failed check or a known mistake is stated, not smoothed over.

## Hard rules
1. Describe what happens and what it means; do not list numbers in place of an explanation.
2. At most about three numbers per paragraph, rounded (1.27, not 1.2734). Every number comes from existing text or code; never invent or estimate one.
3. A table only compares a few things side by side (at most about 5 rows and 4 columns). Prefer a sentence or a picture.
4. No script, file, task or function names in prose. Exception: the builder and search walkthroughs, which explain the program to someone who will change it; name a module only where the reader must open it, at most once per section.
5. No design IDs (`v2_fs_t35_fl05_rect`, `mo_aim_15` ...). Use plain names: "the v0 duct", "the stock duct", "the semicircular alternative duct", and variants by what they change ("the same duct with a 30 degree aim").
6. Never mention: a print coupon or test print; support-volume analysis; "the owner" (state the rule itself); GitHub issue numbers; Claude, Haiku or agents; open questions put to the reader.
7. No "what is not shown" passages or long "limits of this analysis" lists. One short "how far to trust this" paragraph per page at most.
8. Use the words of `docs/GLOSSARY.md` (flange, spout, loft, station, mouth, exit point, aim ...) and link a term on first use. Define a new word there.
9. British spelling (centre, metre), "degrees" written out, a space before units (0.5 mm, 1.4 L/s). Percentages as "5 %", never "per cent" (it reads as pennies).
10. Short paragraphs (2 to 4 sentences) and short sections. A heading says what the section tells ("The v0 duct moves the most air under the nozzle"), not "Results".
11. Every picture has a one-sentence italic caption under it saying what to look at. Add or change pictures with the `doc-figures` skill.
12. No notes, summary or picture-description files. State and plans go in issues, reasons in comments and commit messages.

## Models of the right tone
- `docs/single-duct/BUILDER_WALKTHROUGH.md` (though it lists too many numbers in places)
- `docs/single-duct/FINDINGS_0.1.0.md` (the level for conclusions)

## Detail and review files
- Versions: see 'Versions' in CLAUDE.md; 'v0' is the everyday name of single-duct-0.1.0-beta.
- Layout: one folder per versioned part (`docs/single-duct/`, `docs/search/`, later `docs/sim/`), `docs/GLOSSARY.md` shared; walkthroughs describe the current version (older ones are read at their tags), findings are per design version (`FINDINGS_<version>.md`).
- The full v0 analysis is at tag `single-duct-v0.1.0-beta-analysis-full`. Do not bring its detail back into the docs; point to the tag instead.
- A temporary review file is allowed only when the owner asks for one, and is deleted before merge.
- Write-ups in `designs/split_duct_v0/reports/` also need their front-matter and an index rebuild (see CLAUDE.md, Rules).
