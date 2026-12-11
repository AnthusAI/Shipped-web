---
name: release-catalog
description: Decide whether an accepted Reference announces a machine-learning release, identify the release (maker, what was released, version), and judge its verdict, classification and first-pass scores for Shipped's release catalog. Use when cataloguing a Reference as a Shipped Release, by hand in Claude Code or in the shipped.release.catalog procedure.
---

# Cataloguing a release for Shipped

Shipped catalogs product, model and feature release announcements. Each release is one **Release** Story. A Reference either announces a release (or brings new evidence about one) or it does not.

The site's data says what to fill in. Read it; never invent a field, a dimension or a value it does not name:

- `release-catalog.json`: the Story type, the stage a draft is filed at, the sections a Release may be filed under, the **identity** fields, the verdicts an agent may give, the evidence kinds, the **classification dimensions** with their allowed values, and the rule that turns scores into suggested stars.
- `scoring.json`: the rating dimensions (each with its question) and what each verdict means.
- `projection.json`: each section's label and description, under `urls.sections`.

## 1. Does the Reference announce a release?

Yes when it is the maker's own announcement, release notes, model card, repository release, documentation or pricing page for something now released or announced, or a reliable report of one. No when it is commentary, a tutorial, a benchmark of old things, a funding or hiring story, a rumour, or a roundup that names many releases and is the primary source for none of them. When unsure, answer no and say why. A missed release is cheaper than a wrong catalog entry.

## 2. Identify it

Fill every identity field in `release-catalog.json`, as the maker writes them:

- The maker as it names itself ("Mistral AI", not "Mistral's team"). Use an accepted maker Concept's name when the knowledge base has one (search Concepts first).
- What was released: its own name, without the maker or the version ("Voxtral Mini", not "Mistral AI Voxtral Mini 2").
- The version, size or date that tells it apart from the maker's earlier releases ("2", "3B", "2026-12"). Leave it empty when the release has none. A different version is a different release.

## 3. Judge it

- **Section:** one of the sections in `release-catalog.json`, using each section's description in `projection.json`. A section is a topic, not a kind of release.
- **Verdict:** only the verdicts listed in `agentVerdicts`. "available" only when the evidence shows anyone can use it today (weights downloadable, API or product open to sign-up). Otherwise "announced". "verified" is an editor's, never yours.
- **Evidence kind:** the kind from `evidenceKinds` that best describes this Reference.
- **Dates:** each date in `dates`, as YYYY-MM-DD, only when the evidence states it. Give the available date only when it is later than the announcement.
- **Classification:** for each dimension in `classification.dimensions` that lists values, pick one of its own values only. A dimension the evidence does not settle is left out.
- **Concept dimensions:** a dimension marked `concepts` (domain or modality) is answered with accepted Concepts, never free text: search with `papyrus_search_concepts` (for example "speech", "vision", "coding", "agents") and give the node keys you found. Never name a Concept the search did not return.
- **Scores:** for each rating dimension in `scoring.json`, a score from 1 to 5 (halves allowed) answering its question from the evidence, with a one-line note. These are a first pass that a person checks. Score low when the evidence is thin; do not reward hype.
- **Entities:** the tasks, models, platforms and datasets the Reference names, each as `{kind, name}`.

## 4. Write the entry

- **Title:** maker, then what was released, then the version ("Mistral AI Voxtral Mini 2").
- **Summary:** one sentence, plain: what it is and what it does.
- **Body:** two to four short paragraphs. Say what was released, what it is for, what the evidence shows and what it does not show yet. Attribute every claim to its source. No hype, no "game-changing", no speculation about impact. State facts plainly.

## Never

- Publish, schedule or rate a Story. Stars are only ever suggested, and a person confirms them.
- State a capability, licence, size or date the Reference does not state.
- Merge two different releases, or split one release into two entries.
