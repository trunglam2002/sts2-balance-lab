# Benchmark coverage gaps

The pinned library uses STS2 v0.111.1, Steam build 26655341. See [coverage](benchmarks/vanilla/BENCHMARK_COVERAGE.md) for deck stages and the [vanilla validation report](benchmarks/vanilla/VALIDATION_REPORT.md) for original model evidence.

- Tier A contains forced order fixtures and seeded mid-stage comparisons. Tier B covers developed mid and late decks. Tier C covers late high-roll decks. Deck recipes are conditional and draft frequency is UNKNOWN.
- Fixed synthetic enemy profiles leave named encounter AI, phase changes, run economy and multiplayer outside the model. Runtime equivalence remains UNKNOWN.
- Search uses a bounded heuristic and approximates future draws. Its outcome can depend on action order, policy hooks and effect coverage. Seed samples measure the supplied fixtures.
- Match roles, budgets, setup, stage and profile before interpreting differences. Report unsupported mechanics and missing matched cases with the evidence needed to close each gap.

## Regeneration order

After updating data and replay handlers for a new build, regenerate the lower-level library before the seeded index.

```text
python -B scripts/ironclad_library.py
python -B scripts/vanilla_library.py all
python -B scripts/vanilla_calibration.py
python -B -m unittest discover -s tests -q
```
