# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

This is a CTR optimization project for Wildberries/Ozon marketplace product cards (brand: Rumbox). The main product is article **402306226 «8 Миров»** — a sticker activity set. The goal is to grow card CTR from 0.04 to 0.12–0.15 through A/B testing of main photos and image generation prompts.

## Entry Point

Always start from **`knowledge/MOC.md`** — the master navigation map. It tells you the current test phase, active hypotheses queue, and which documents to read first for any given task.

### Required reading order before any prompt or hypothesis work:
1. `knowledge/ctr/ab-tests-log.md` — current test phase
2. `knowledge/ctr/ctr-benchmark.md` — niche benchmarks
3. `knowledge/competitors/search-results-patterns.md` — competitor patterns
4. `knowledge/design/first-photo-rules.md` — confirmed rules + hypothesis queue
5. `knowledge/product/forbidden-claims.md` — what cannot be shown/claimed

## Key Rules (non-negotiable)

### Image generation prompts
- **ALL prompts must be written in Russian only** — this is a fixed project rule, not negotiable
- Every prompt must pass the 4-criterion audit defined in `knowledge/design/prompt-rules.md` before finalization
- Always attach reference images from project folders (see `knowledge/design/prompt-rules.md` Rule №1 for the reference catalog)
- Key reference folder: `data/references/real-photos/` + `assets/WB_Lider/402306226/`

### Design rules (confirmed by tests)
- Main object must occupy 60–70% of frame
- Single large element beats multiple small equal objects (Тест #1 result)
- Tilt object 5–15° for visual volume without cropping

## Scripts

```bash
python scripts/preflight_check.py        # validate data before running analysis agent
python scripts/diagnostics.py           # full diagnostics
python scripts/integration_check.py     # check integrations
python scripts/test_runner.py           # run all script checks
python scripts/test_runner.py --script image_watcher  # single script check
python scripts/test_runner.py --fix     # attempt auto-fix
```

## Repository Structure

```
knowledge/          ← accumulated know-how (read before acting)
  MOC.md            ← MASTER NAVIGATION MAP — start here
  design/           ← prompt rules, first-photo rules
  ctr/              ← A/B test log, benchmarks, winning/failed patterns
  product/          ← product facts, 8-worlds map, forbidden claims
  audience/         ← 7 audience segments, hypothesis matrix
  competitors/      ← competitor visual and SEO patterns
  wb/               ← WB ad clusters, SEO, promotion rules

data/
  references/       ← real product photos (reference images for prompts)
  reviews/          ← customer reviews CSVs
  manifests/        ← JSON manifests of image collections
  input/            ← competitor SKU lists (wb/ozon)

outputs/            ← dated deliverables (prompts, analyses, hypotheses)
  prompts/          ← ready-to-use image generation prompts (*-READY.md = final)
  hypotheses/       ← hypothesis documents
  final-cards/      ← card briefs (ТЗ)

assets/
  WB_Lider/         ← downloaded card images of leaders + our product
  WB_new_konkurent/ ← competitor card images

scripts/            ← Python utilities for data collection and validation
logs/               ← script run logs
```

## Outputs Naming Convention

Files in `outputs/prompts/` ending in `-READY.md` are finalized prompts ready for generation. Dated filenames use `YYYY-MM-DD` prefix.
