"""Run deterministic balance tools. Run with --help for supported commands."""
import argparse
import html
import json
from pathlib import Path

from balance_data import candidates, compare_cs, load_custom, pool_stats, vanilla_cards
from balance_ledger import ledger
from balance_progression import compare, progression
from update import ROOT, UNKNOWN, key, load

SKILLS = {
    "full": ("character-analysis", "archetype-discovery", "card-balance", "combo-analysis",
             "peak-power-analysis", "trade-off-analysis", "balance-review"),
    "identity": ("character-analysis",),
    "archetypes": ("character-analysis", "archetype-discovery"),
    "cards": ("card-balance",),
    "combos": ("combo-analysis",),
    "peak": ("combo-analysis", "peak-power-analysis"),
    "tradeoffs": ("trade-off-analysis",),
    "review": ("balance-review",),
}


def route(topics):
    selected = set()
    for topic in topics:
        selected.update(SKILLS[topic])
    return [f".agents/skills/{skill}/SKILL.md" for skill in SKILLS["full"] if skill in selected]


def inspect_custom(path, references, cs, limit, game_version=None, scope_override=None):
    custom = load_custom(path)
    snapshot = load(ROOT / "data/manifest.json")
    for field, override in (("game_version", game_version), ("scope", scope_override)):
        if override is not None:
            if custom["character"].get(field, UNKNOWN) not in (UNKNOWN, override):
                raise ValueError(f"Supplied {field} conflicts with the file metadata.")
            custom["character"][field] = override
    version = custom["character"].get("game_version", UNKNOWN)
    scope = custom["character"].get("scope", UNKNOWN)
    same = version == snapshot["game_version"] and scope == snapshot["scope"]
    vanilla = list(vanilla_cards()) if references and same else []
    rows = custom["cards"]
    by_id = {key(card["id"]): card for card in rows}
    comparisons = []
    for binding in cs:
        card_id, separator, filename = binding.partition("=")
        if not separator or key(card_id) not in by_id or not filename:
            raise ValueError("--cs expects KNOWN_CARD_ID=path.cs")
        comparisons.append(compare_cs(by_id[key(card_id)], Path(filename)))
    custom.update(pool=pool_stats(rows), benchmark={"game_version": snapshot["game_version"],
                  "build_id": snapshot["build_id"], "scope": snapshot["scope"],
                  "compatibility": "MATCHED" if same else "UNCONFIRMED",
                  "source": "data/manifest.json"},
                  gaps={card["id"]: [field for field, value in card.items() if value == UNKNOWN]
                        for card in rows},
                  references={card["id"]: candidates(card, vanilla, limit) for card in rows}
                  if references and same else {},
                  source_comparison=comparisons)
    return custom


def export_report(data, folder):
    folder = folder.resolve()
    protected = [ROOT / name for name in ("data", "research", "sources", ".agents", "scripts", "templates", "export", "benchmarks", "tests", "docs", "licenses")]
    if any(folder == root or folder.is_relative_to(root) for root in protected):
        raise ValueError("Choose a separate output directory for analysis reports.")
    data_text = json.dumps(data, ensure_ascii=False, indent=2)
    fence = "~" * (max((len(word) for word in data_text.split() if set(word) == {"~"}), default=2) + 1)
    if data.get("report_kind") == "benchmark":
        lines = [f'# {data["name"]}', "", "**Evidence** ? CALCULATED within the replay model",
                 "**Game runtime** ? UNKNOWN", ""]
        if data["change"]:
            lines.extend([f'**Patch** ? {data["change"]}', ""])
        for case in data["cases"]:
            lines.extend([f'## {case["id"]}', "",
                          f'**Budget mismatches** ? {case["budget_mismatches"] or "None recorded"}', ""])
            for key, label in (("vanilla_comparison", "Vanilla to custom"),
                               ("patch_comparison", "Baseline to patch")):
                if key in case:
                    summary = case[key]
                    lines.extend([f'**{label}** ? {summary["termination_transitions"]}',
                                  f'**Median paired deltas** ? ' + str({
                                      field: value["median"] for field, value in summary["paired_delta"].items()
                                  }), ""])
    elif "steps" in data:
        lines = [f'# {data["name"]}', "", f'**Status** · {data["status"]}', "",
                 f'**Totals** · {data["totals"]}', "", "## Evidence by step", ""]
        lines.extend(f'- {s["step"]}. {s["label"]} · {s["status"]} · {", ".join(s["evidence"])}'
                     for s in data["steps"])
    elif "left" in data:
        lines = ["# Combat comparison", "", f'**Status** · {data["status"]}', "",
                 f'**Paired turns** · {data["paired_turns"]}', "",
                 f'**Budget mismatches** · {", ".join(data["budget_mismatches"]) or "None"}', "",
                 data["interpretation"]]
    elif "turns" in data:
        lines = [f'# {data["name"]}', "", f'**Status** · {data["status"]}', ""]
        for row in data["turns"]:
            summary = row.get("reason") or (f'damage {row["damage"]}, total {row["cumulative_damage"]}, '
                                            f'Block {row["block_before_enemy"]}, HP loss {row["hp_loss"]}')
            lines.append(f'- Turn {row["turn"]}: {row["status"]} · {summary}')
    else:
        lines = ["# Custom cardpool review inputs", "",
                 f'**Cards** · {len(data["cards"])}', "",
                 f'**Benchmark compatibility** · {data["benchmark"]["compatibility"]}', "",
                 "## Cardpool", ""]
        lines.extend(f'- {field} · {counts}' for field, counts in data["pool"].items())
    markdown = "\n".join([*lines, "", "## Trace and input data", "", fence + "json", data_text, fence, ""])
    web = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Balance report</title>'
           '<style>body{font:16px system-ui;max-width:1000px;margin:2rem auto;padding:0 1rem}'
           'pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f3f6;padding:1rem}</style>'
           f'<h1>{html.escape(lines[0][2:])}</h1><pre>{html.escape(chr(10).join(lines[1:]))}</pre>'
           f'<h2>Trace and input data</h2><pre>{html.escape(data_text)}</pre></html>\n')
    files = {"report.json": data_text + "\n", "report.md": markdown, "report.html": web}
    folder.mkdir(parents=True, exist_ok=True)
    if any((folder / name).exists() for name in files):
        raise FileExistsError("Report already exists. Choose another output directory.")
    for name, content in files.items():
        with (folder / name).open("x", encoding="utf-8") as out:
            out.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    custom = commands.add_parser("inspect", help="parse, validate and profile a custom cardpool")
    custom.add_argument("input", type=Path)
    custom.add_argument("--game-version")
    custom.add_argument("--scope")
    custom.add_argument("--references", action="store_true")
    custom.add_argument("--cs", action="append", default=[])
    custom.add_argument("--limit", type=int, default=3)
    custom.add_argument("--out", type=Path, required=True)
    combo = commands.add_parser("combo", help="calculate an explicitly authored ledger")
    combo.add_argument("input", type=Path)
    combo.add_argument("--out", type=Path, required=True)
    combat = commands.add_parser("progression", help="validate card zones and calculate an authored combat")
    combat.add_argument("input", type=Path)
    combat.add_argument("--out", type=Path, required=True)
    paired = commands.add_parser("compare", help="compare two authored combats after checking their budgets")
    paired.add_argument("left", type=Path)
    paired.add_argument("right", type=Path)
    paired.add_argument("--out", type=Path, required=True)
    routing = commands.add_parser("route", help="resolve skill files in review order")
    routing.add_argument("topics", choices=tuple(SKILLS), nargs="+")
    args = parser.parse_args()
    try:
        if args.command == "route":
            print(*route(args.topics), sep="\n")
            return 0
        if args.command == "inspect":
            if args.limit < 1:
                raise ValueError("--limit must be positive.")
            result = inspect_custom(args.input, args.references, args.cs, args.limit, args.game_version, args.scope)
        elif args.command == "progression":
            result = progression(load(args.input))
        elif args.command == "compare":
            result = compare(progression(load(args.left)), progression(load(args.right)))
        else:
            result = ledger(load(args.input))
        export_report(result, args.out)
        print(args.out)
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
