---
name: balance-character
description: Run an STS2 custom-character Quick Review, Full Benchmark, or Balance Patch from local mod inputs and the pinned vanilla reference library.
---

# balance-character

Start at the release root. Read AGENTS.md, KNOWLEDGE_INDEX.md and the relevant sections of USAGE.md and docs/ADAPTERS.md. Identify the input revision, game build, scope and requested mode. Default to Full Benchmark for a comprehensive evaluation. Create a new run directory under reports/ and record relative evidence paths, input hashes and assumptions there. Read the specialist skills selected by `python -B scripts/balance.py route <topics>` and apply them within this session.

## Quick Review

Route identity, archetypes, cards and combos. Read the cardpool, starter and relics, identify resources and mechanics, then profile archetypes, comparable cards and plausible combinations. Use inspect and focused combo ledgers as needed. Read only the vanilla rows relevant to the conclusions. Write a concise report with the top findings, supporting evidence and unresolved mechanics.

## Full Benchmark

1. Ingest HTML, Markdown, JSON or the supplied source. Inspect C# handlers for exact costs, upgrades, order and effects. If supplied a DLL, use available local static metadata or a decompiler on the custom assembly, preserve its hash, and use source/HTML alongside it if available. Normalize to sources/custom.schema.json and run inspect. Map card, relic, resource and lifecycle triggers. Record inaccessible rules as UNKNOWN.
2. Route full. Apply character-analysis, archetype-discovery, card-balance and combo-analysis in order. Trace resource economy, rarity gates and fallback lines. Apply peak-power-analysis to attainable, high-roll and theoretical ceilings.
3. Create isolated Python adapter and focused tests for unsupported mechanics in the run directory. Reuse shared handlers. Check normal, cap, ordering, upgrade and failure cases plus deterministic verification and policy projection before running affected decks. Build and test the adapter yourself. Exclude unresolved mechanics from quantified cases and document coverage gaps.
4. Build reference decks for the viable archetypes by stage and tier. Use docs/ADAPTERS.md and the pinned vanilla index to match acquisition, upgrades, size, relics, Energy, stage, scenario, setup, HP profile and policy. Run custom_benchmark.py and preserve plans and traces. Use authored progression or ledger cases where seeded coverage is missing. Identify budget mismatches and functional differences before interpreting any pair.
5. Compare vanilla and describe consistency across seeds and enemy profiles, including median/dispersion where supported, termination, effective defense, setup tax and failure modes. Apply trade-off-analysis for Power–Cost–Risk, Breadth, Tax and SelfCover.
6. Test targeted counterfactuals against the saved baseline under the same plan. Test individual changes before combinations. Apply balance-review to link recommendations to the measured effects, side effects, uncertainty and playtest conditions.
7. Generate a dashboard and use the report templates specified by balance-review. Include trace links, version and scope, evidence labels, policy and runtime limits, and BENCHMARK_GAPS.md where coverage is incomplete. Check links and the agreement between technical and designer conclusions.

## Balance Patch

Find the existing benchmark JSON, unchanged plan, source revision and adapter or recreate missing prerequisites with the Full Benchmark procedure as far as evidence permits. Preserve the baseline. Write and test a separate adapter for each proposed buff/nerf, then invoke custom_benchmark.py with the existing plan, --baseline and --change. For a deck or acquisition change, keep a separately stated design scenario and explicitly document differences in budget. Compare paired deltas, termination and archetype impact with identical conditions. Report a prioritized patch list and conditions to verify in game. Preserve existing input and results.

Label claims VERIFIED, CALCULATED, ESTIMATED or UNKNOWN and link them to primary evidence or traces. Use the deterministic tools for arithmetic and replay; use Codex for source interpretation, adapter design and report reasoning.
