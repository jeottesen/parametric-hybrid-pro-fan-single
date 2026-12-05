---
name: writing-docs
description: Use when writing or editing the published technical docs in this repo (docs/single-duct/FINDINGS_0.1.0.md and BUILDER_WALKTHROUGH.md, docs/search/WALKTHROUGH.md, docs/GLOSSARY.md, READMEs, release notes, PR descriptions), when explaining the duct, its results or its limits in prose for readers, or when shortening, restructuring or fact-checking such a doc. Not for phase reports and team reports (plain reporting, they may name the owner's decisions, plans and issues), and not for the owner's personal history narrative, which has its own brief and lives on its own branch.
---

# Writing published docs for this repo

## Audience and story
- The reader is a scientifically minded hobbyist who knows a few CAD words (sketch, loft, fillet) but not this project. They want what was built, what it achieved, what held it back and what comes next, not which script ran which test.
- The story: a hobby print-cooling duct (BigBox Hybrid printhead, one E3D V6 nozzle, a 4020 blower). v0 is the first attempt, by someone who is not a CAD designer. In simulation it beats the stock duct and the semicircular alternative; no duct has been printed and tested yet. The analysis then found its limits (aim, folds, a mouth that cannot face left); v1 is built with those in mind.
- Tone: plain, confident, honest. State flaws as facts, without apology, drama or hype.

## Hard rules (three)
1. **No invented numbers.** Every number comes from existing text or code, because a made-up figure is quoted as fact.
2. **Never claim a part is printed or working** unless it was printed and tested.
3. **State failures plainly:** a failed check, a skipped step and a known mistake are said, not smoothed over.

## Style (guidance, each with its reason)
- Explain what happens and what it means rather than listing numbers; about three rounded numbers per paragraph (1.27, not 1.2734), because readers keep an idea, not a table.
- A table only for a side-by-side of a few things (about 5 rows, 4 columns); otherwise a sentence or a picture.
- Keep script, file, task and function names out of prose, because readers will not open them. Exception: the builder and search walkthroughs, for someone who will change the program; name a module only where the reader must open it.
- Use plain names instead of design IDs ("the v0 duct", "the stock duct", "the same duct with a 30 degree aim"), because IDs mean nothing to the reader.
- Readers do not know the owner, the agents, the issue numbers, print coupons, support-volume analysis or open questions; leave them out unless the page is about them. State a rule itself rather than "the owner's rule".
- Skip "what is not shown" passages; one short "how far to trust this" paragraph per page, because long caveat lists bury the finding.
- Use the words of `docs/GLOSSARY.md` and link a term on first use; define new words there, so the vocabulary stays one set.
- British spelling (centre, metre), "degrees" written out, a space before units (0.5 mm, 1.4 L/s), percentages as "5 %" (the owner's taste; "per cent" reads as pennies).
- Short paragraphs (2 to 4 sentences) and headings that say what the section tells ("The v0 duct moves the most air under the nozzle"), because readers skim.
- Every picture gets a one-sentence italic caption saying what to look at; add or change pictures with `doc-figures`.
- No notes, summary or picture-description files; state and plans go in issues, reasons in comments and commit messages, because side files go stale.

## Models of the right tone
`docs/single-duct/BUILDER_WALKTHROUGH.md` (though it lists too many numbers in places) and `docs/single-duct/FINDINGS_0.1.0.md` (the level for conclusions).

## Related
- Versions: the `versioning` skill; "v0" is the everyday name of single-duct-0.1.0-beta. Docs layout is there too.
- The full v0 analysis is at tag `single-duct-v0.1.0-beta-analysis-full`; point to the tag instead of bringing its detail back.
- A temporary review file is allowed only when the owner asks for one, and is deleted before merge.
- Write-ups in `designs/split_duct_v0/reports/` also need front-matter and an index rebuild (CLAUDE.md, Rules).
