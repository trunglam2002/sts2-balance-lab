# Release validation · 1.0.0

Vanilla Solo · STS2 v0.111.1 · Steam build 26655341

| Check | Status | Evidence |
| --- | --- | --- |
| Regression and replay integrity | 69 passed in both locations | Windows Python 3.15.0. Ran from the release root (96.913 s) and a relocated temporary copy with spaces in its path and PYTHONPATH removed (110.282 s). Verified 902 authored replay fixtures and 6,200 seeded replay samples in 900 groups, including stored metrics and aggregates. |
| Skill and knowledge paths | Verified | Checked all eight skill frontmatters, root routing and local Markdown links. Template links between generated pages resolve in the report directory. |
| Vanilla knowledge database | Verified | The five normalized character pools and shared tables match the release export. Starter references resolve. The pinned artifact inventory and its recorded hashes match the source lock format. |
| Reports | Verified | The CLI smoke test generates and reads JSON, Markdown and HTML for a generic custom adapter and a paired damage patch. Both bundled vanilla dashboards passed Node.js JavaScript syntax checks. |
| Packaging | Verified by inventory and pattern scan | The allowlist includes readable source, documentation and benchmark/data tables. Scanned for credentials, private paths, email addresses and private project identifiers. Both input and output directories are empty. Source URLs, hashes, historical assembly hash and third-party notices are retained. |
| Linux runtime | Pending | WSL distribution discovery returned Access Denied. Checked Python 3.10 grammar and portable relative paths. Runtime execution used Windows and Python 3.15.0. |
| Master skill in a fresh Codex session | Pending | Local Codex CLI reported that it could not find its home directory. Skill frontmatter, folder placement and command routing were exercised locally. |
| In-game runtime validation | UNKNOWN | Deterministic replay verifies the Python model. Engine timing, encounter AI and unsupported interactions require matching runtime evidence. HTML dashboard interaction in a real browser was outside this validation. |
| Upstream raw audit and new-game update | Pending | Raw downloads are optional and outside the offline release. Recorded metadata and normalized data were checked locally. Fetching, verifying upstream raw bytes and rebuilding for a different game build were outside this validation. |

## Reproduction

```text
python -B -m unittest discover -s tests -q
python -B scripts/balance.py route full
```

See [benchmark coverage](benchmarks/vanilla/BENCHMARK_COVERAGE.md) and [policy limitations](benchmarks/vanilla/KNOWN_LIMITATIONS.md). Search is a depth-3, width-3 heuristic capped at 30 projected actions per decision. Seeded groups use synthetic encounters. Late pilot groups use three seeds. Runtime eligibility and expected reward frequencies remain UNKNOWN.

The shareable tables retain factual fields, entity identifiers and curated mechanic notes. Localization fields are UNKNOWN and asset references are excluded. The upstream checksum manifest still describes the pinned source files. It can be used to verify separately retrieved inputs.
