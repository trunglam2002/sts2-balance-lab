"""Run a local custom adapter against pinned seeded vanilla cases."""
import argparse
from collections import Counter
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

from balance import export_report
from benchmark_metrics import normalize
from combat_replay import require
from ironclad_replay import METADATA, ROOT, read
from update import digest
from vanilla_calibration import aggregate, compile_seeded, stats
from vanilla_replay import VanillaReplay

LIBRARY = ROOT / "benchmarks/vanilla"


def load_adapter(path):
    spec = spec_from_file_location("lab_custom_adapter", path)
    require(spec is not None and spec.loader is not None, "Adapter must be a local Python file")
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    engine = module.Adapter
    require(issubclass(engine, VanillaReplay), "Adapter must extend VanillaReplay")
    return engine


def budget(deck):
    acquired = deck["acquisition_assumptions"]
    return dict(size=sum(row["count"] for row in deck["cards"]),
                upgrades=sum(row["count"] * row["upgrade"] for row in deck["cards"]),
                added_by_rarity=dict(+Counter(acquired["added_by_rarity"])),
                removals=sum(acquired["removed"].values()),
                base_energy=deck["base_energy"],
                additional_relics=sorted(deck["additional_relics"]))


def compare_runs(before, after):
    require(before and [r["trace"]["seed"] for r in before] == [r["trace"]["seed"] for r in after],
            "Paired runs require the same seeds in the same order")
    a = [r["metrics"] for r in before]
    b = [r["metrics"] for r in after]
    return dict(before=aggregate(a), after=aggregate(b),
                termination_transitions=dict(Counter(f"{x['termination']} -> {y['termination']}"
                                                      for x, y in zip(a, b))),
                paired_delta={field: stats([y["totals"][field] - x["totals"][field]
                                           for x, y in zip(a, b)]) for field in a[0]["totals"]})


def benchmark(plan, engine, adapter_sha256, baseline=None, change=None):
    index_path = LIBRARY / "vanilla-benchmark.json"
    library_sha256 = digest(index_path)
    library = read(index_path)
    decks = {row["id"]: row for row in library["decks"]}
    scenarios = {row["id"]: row for row in library["scenarios"]}
    groups = {row["bundle_key"]: row for row in library["seeded_groups"] if row["policy"] == "search"}
    @lru_cache(maxsize=None)
    def bundle(path):
        return read(LIBRARY / path)

    require(plan["cases"], "Plan requires at least one case")
    if baseline is not None:
        require(isinstance(change, str) and change.strip(), "Describe the patch")
        require(baseline["plan"] == plan and baseline["library_sha256"] == library_sha256,
                "Patch must reuse the baseline plan and vanilla index")
    previous = {row["id"]: row for row in baseline["cases"]} if baseline is not None else {}
    cases = []
    seen = set()
    for case in plan["cases"]:
        deck, reference = case["deck"], case["reference"]
        require(all(deck.get(k) == v for k, v in METADATA.items()), "Unsupported version or scope")
        require(reference in groups, f"Select a seeded search bundle_key: {reference}")
        group = groups[reference]
        vanilla = decks[group["deck"]]
        require(all(deck[key] == vanilla[key] for key in ("tier", "stage")), "Tier/stage mismatch")
        scenario = dict(scenarios[group["scenario"]], hp_profile=group["hp_profile"], player=group["player"])
        if group["hp_profile"] == "native":
            hp = plan["starting_hp"]
            scenario["player"] = dict(group["player"], hp=hp, max_hp=hp)
        identifier = (deck["id"], reference)
        identifier = "/".join(identifier)
        require(identifier not in seen, "Duplicate benchmark case")
        seen.add(identifier)
        mismatches = {key: [value, budget(vanilla)[key]] for key, value in budget(deck).items()
                      if value != budget(vanilla)[key]}
        rows = []
        for seed in group["seeds"]:
            trace, result = compile_seeded(engine, deck, scenario, seed, "search")
            rows.append(dict(trace=trace, metrics=normalize(result)))
        vanilla_rows = bundle(group["bundle"])[reference]
        row = dict(id=identifier, reference=reference, scenario=scenario,
                   budget_mismatches=mismatches, runs=rows,
                   vanilla_comparison=compare_runs(vanilla_rows, rows))
        if baseline is not None:
            prior = previous[identifier]
            require(prior["scenario"] == scenario, "Patch scenario differs from baseline")
            row["patch_comparison"] = compare_runs(prior["runs"], rows)
        cases.append(row)
    return dict(METADATA, report_kind="benchmark", name=plan["name"], status="CALCULATED",
                runtime_validation="UNKNOWN", adapter_sha256=adapter_sha256, library_sha256=library_sha256,
                baseline_adapter_sha256=baseline["adapter_sha256"] if baseline is not None else None,
                change=change, plan=plan, cases=cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--change")
    args = parser.parse_args()
    if bool(args.baseline) != bool(args.change):
        parser.error("--baseline and --change are used together")
    try:
        result = benchmark(read(args.plan), load_adapter(args.adapter), digest(args.adapter),
                           read(args.baseline) if args.baseline else None, args.change)
        export_report(result, args.out)
    except (OSError, ValueError, KeyError, TypeError, NotImplementedError) as error:
        parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    main()
