# Phase 4 · Character review

Publish these pages with a shared navigation bar. Use the same scenario IDs across sections.

| Page | Decision or evidence |
| --- | --- |
| index.html | Verdict, links, what is known, largest gaps and the first experiment |
| gameplay-guide.html | Early/Mid/Late deck examples for each archetype. Show copies, upgrades, acquisition gates and low-roll/normal/high-roll variations. Describe how to pilot and recover each |
| archetype-ranking.html | Rank or tie each archetype by stage, frontload, sustained damage, burst, defense, consistency, setup, trade-off and draft access. Attach a reason and evidence for each ordering. Distinguish qualitative ordering from measured results and mark unsupported dimensions UNKNOWN |
| vanilla-comparison.html | Archetype-level pair, budget table and paired outcomes. Match patch, mode, stage, horizon, enemy profile, deck size/upgrades, Energy, setup, and rare/relic budgets. Treat isolated cards as role anchors only. Explain rejected or partial comparisons |
| power-analysis.html | Continuous combat traces with draw/reshuffle, damage per turn/cumulative, Block, HP loss, Energy, draw, resource gains/spends and setup. Separate attainable play, weak draws and high-roll combos. Mark unsupported turns UNKNOWN |
| balance-recommendations.html | Issue, relevant vanilla anchor, mechanism or stat change, at least two alternatives when possible, recalculated combos, archetype impact, collateral risks, and interactions between edits. Order experiments and specify when to stop |
| technical-report.html | Full audit, original evidence, scenario inputs and validation, reference provenance, unsupported features and deterministic outputs |

A low-roll or high-roll sample is a conditional case. Do not infer its frequency from a forced draw order. A paired trace demonstrates its authored policies and opponent only. Leave quantitative deck rankings UNKNOWN if those inputs cannot represent the run. If the knowledge base lacks the required evidence or tooling, publish BENCHMARK_GAPS.md. Link existing raw ledgers and provide replay input files for new sequences.

