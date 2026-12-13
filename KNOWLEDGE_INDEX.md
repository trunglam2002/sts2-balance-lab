# Knowledge index

## Audit

| Status | Data | Use |
| --- | --- | --- |
| VERIFIED at source | [data/manifest.json](data/manifest.json), [source notes](docs/DATA_SOURCES.md), [normalized schema](docs/DATA_SCHEMA.md) | Vanilla Solo v0.111.1, Steam build 26655341. Codex is commit-pinned. Treat individual fields as source-backed and retain UNKNOWN where the extractor lacks evidence. |
| CALCULATED | [quantitative-summary.json](research/quantitative-summary.json) | Recomputed 23 of 23 rarity/cost/metric groups and all five pool counts from the normalized JSON. The metric is the raw numeric field divided by positive printed Energy. It omits hit count, Stars, effects and draw. |
| ESTIMATED | [archetype benchmark](research/03-archetype-benchmark.md), [trade-off framework](research/08-trade-off-framework.md), [balance framework](research/11-balance-framework.md) | Hypotheses and review vocabulary. Preserve the stated setup, acquisition and failure assumptions. |
| UNKNOWN pending evidence | [benchmarks.json](research/benchmarks.json), [source notes](research/SOURCE-NOTES.md), [quality report](docs/DATA_QUALITY_REPORT.md) | Research transcribes examples. `CALCULATED_IN_SOURCE_REPORT` establishes provenance of a claim. Recheck the card fields and order before classifying a case as CALCULATED. Turn 1–10, bad-draw distributions, caps, runtime and incomplete upgrades require further evidence. |

Research declares the same game version and build as the benchmark. Its source notes describe a reconstruction and include moving links. [Export JSON](export/database.json) is a convenience copy and [source_comparison.json](export/source_comparison.json) exposes parser differences. Archive character version is provisional. The audit uses the normalized tables and manifest as its entry point.

## Read by task

| Work | Open first | Read next if needed |
| --- | --- | --- |
| Identity or starter | `data/vanilla/<character>/character_summary.md` and `starter_deck.json` | `mechanics.json`, [identity research](research/01-character-identity.md), [relic research](research/10-relic-benchmark.md) |
| Archetypes | [archetype benchmarks](research/03-archetype-benchmark.md) and target character cardpool | [setup and scaling](research/07-setup-and-scaling.md) |
| Card comparison | CLI `inspect --references` and cited card rows | [power budgets](research/02-card-power-budget.md), [damage](research/04-damage-benchmark.md), [defense](research/05-defense-benchmark.md) |
| Combo or peak | [combo benchmarks](research/09-combo-benchmark.md) and exact entities | [resource economy](research/06-resource-economy.md), [game mechanics](docs/GAME_MECHANICS.md), `data/shared/powers.json` |
| Trade-off | [trade-off framework](research/08-trade-off-framework.md) | [balance framework](research/11-balance-framework.md) and the relevant card and combo reports |
| Encounter coverage | `data/shared/encounters.json`, `monsters.json`, `ascensions.json` | Pick concrete HP, intent and targeting profiles and check the quality report. |

Use category plus ID to resolve entity references. Character pools are under `data/vanilla/<character>`. Colorless and tokens are in `data/shared/colorless_cards.json` and `other_cards.json`. For field provenance, consult the manifest URL and corresponding raw table. Open the bundled export when a consumer needs all tables in one file.

## Recheck của Phase 3

| Chuỗi từ research | Kết quả ledger | Điều kiện chính |
| --- | --- | --- |
| Accuracy, Blade Dance, ba Shiv | CALCULATED · 24 damage | Accuracy đã active, có ba slot trống, một mục tiêu sống qua ba hit và chưa áp modifier khác |
| Feel No Pain, Second Wind | CALCULATED · 24 Block | Feel No Pain đã active, ba card đủ điều kiện Exhaust |
| Sacrifice | CALCULATED · 60 Block | Osty sống với Max HP 20, tiêu hao Osty |

Các fixture giữ điều kiện và ID nguồn tại `tests/fixtures/`. Phép tính kiểm lại kết quả tĩnh cho tình huống đã kê khai.
