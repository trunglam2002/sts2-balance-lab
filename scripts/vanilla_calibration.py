"""Generate the Phase 7 library. Run from any directory with vanilla_calibration.py."""

from collections import Counter, defaultdict
from importlib import import_module
import json
from pathlib import Path
from random import Random
from statistics import median

from benchmark_metrics import normalize
from benchmark_policy import BUDGET, DEPTH, WIDTH, choices, discard_order, greedy_ironclad, search
from combat_replay import instances, require
from ironclad_library import dump, write_report
from ironclad_replay import LIBRARY, METADATA, ROOT, Replay, read, verify as verify_ironclad
from vanilla_library import CHARACTERS, OUTPUT, compile_replay
from vanilla_replay import verify

SEEDS = tuple(range(7100, 7110))
PILOT_SEEDS = SEEDS[:3]
ENGINES = {"ironclad": Replay, **{key: getattr(import_module(f"{key}_mechanics"), key.title())
                                 for key in CHARACTERS}}

# Developed and high-roll targets use cards already covered by the replay models.
# Each high-roll adds two copies to the developed late package.
RECIPES = {
    "ironclad": {
        "strength": ("TWIN_STRIKE", "DEMON_FORM", "VAJRA"),
        "exhaust": ("ASHEN_STRIKE", "SECOND_WIND", "BAG_OF_PREPARATION"),
        "hp-loss": ("SPITE", "RUPTURE", "ANCHOR"),
        "block": ("BODY_SLAM", "BARRICADE", "ANCHOR"),
    },
    "silent": {
        "poison": ("POISONED_STAB", "NOXIOUS_FUMES", "LANTERN"),
        "shiv": ("BLADE_DANCE", "ACCURACY", "VAJRA"),
        "discard-sly": ("MEMENTO_MORI", "TACTICIAN", "BAG_OF_PREPARATION"),
        "draw-burst": ("BACKFLIP", "SPEEDSTER", "LANTERN"),
    },
    "defect": {
        "orb-focus": ("BALL_LIGHTNING", "DEFRAGMENT", "LANTERN"),
        "frost-defense": ("COLD_SNAP", "GLACIER", "ANCHOR"),
        "zero-recursion": ("CLAW", "ALL_FOR_ONE", "VAJRA"),
        "energy-power": ("CHARGE_BATTERY", "SUPERCRITICAL", "BAG_OF_PREPARATION"),
    },
    "regent": {
        "stars": ("SOLAR_STRIKE", "COMET", "LANTERN"),
        "forge": ("WROUGHT_IN_WAR", "FURNACE", "VAJRA"),
        "skill-chain": ("LUNAR_BLAST", "MAKE_IT_SO", "BAG_OF_PREPARATION"),
        "card-creation": ("SUPERMASSIVE", "PILLAR_OF_CREATION", "LANTERN"),
    },
    "necrobinder": {
        "osty-summon": ("AFTERLIFE", "GRAVE_WARDEN", "ANCHOR"),
        "doom": ("NEGATIVE_PULSE", "SCOURGE", "LANTERN"),
        "soul": ("REAVE", "SOUL_STORM", "BAG_OF_PREPARATION"),
        "ethereal": ("DEFILE", "PULL_FROM_BELOW", "BAG_OF_PREPARATION"),
    },
}


def developed(base, tier, starter, pool):
    character = base["character"]
    common, payoff, relic = RECIPES[character][base["archetype"]]
    catalog = ENGINES[character].catalog
    additions = [common] if tier == "B" else [common, common, payoff]
    levels = [(key, int((key, 1) in catalog)) for key in additions]
    spelling = [key + ("+" if level else "") for key, level in levels]
    counts = Counter({(row["id"], row["upgrade"]): row["count"] for row in base["cards"]})
    counts[f"STRIKE_{character.upper()}", 0] -= 1
    counts.update(levels)
    cards = [dict(id=key, upgrade=level, count=count) for (key, level), count in counts.items() if count > 0]
    require(all(n >= 0 for n in counts.values()), "Recipe removes unavailable Strike")
    require(all(row["id"] in pool and not pool[row["id"]]["multiplayer_only"] for row in cards),
            "Recipe includes unsupported Solo card")
    observed = Counter()
    for row in cards:
        observed[row["id"]] += row["count"]
    starting = Counter(starter["cards"])
    added = observed - starting
    rarity = Counter()
    for key, count in added.items():
        rarity[pool[key]["rarity"]] += count
    additional = [relic] + (["ECTOPLASM"] if tier == "C" else [])
    return dict(base, id=f"{character}-{base['archetype']}-{base['stage']}-{tier.lower()}",
                tier=tier, cards=cards, core_cards=sorted(set(base["core_cards"]) | {common, payoff} & set(observed)),
                additional_relics=additional,
                acquisition_assumptions=dict(
                    reference_deck=base["id"], added=dict(added), removed=dict(starting - observed),
                    added_by_rarity=dict(rarity), upgrade_budget=sum(row["count"] for row in cards if row["upgrade"]),
                    increment=spelling,
                    relic_rewards=additional, offer_rates="UNKNOWN",
                    energy="3 base; LANTERN +1 on T1 where present; ECTOPLASM +1 every turn where present",
                    conditions=(f"Acquire {', '.join(spelling)}, remove one more Strike, acquire {relic}."
                                + (" Also acquire ECTOPLASM "
                                   "and accept loss of future Gold income." if tier == "C" else ""))),
                trade_offs=base["trade_offs"] + (" Ectoplasm trades future Gold income for Energy." if tier == "C" else ""))


def scenario_with_hp(scenario, starter, profile):
    hp = 80 if profile == "normalized" else starter["starting_hp"]
    return dict(scenario, hp_profile=profile, player=dict(scenario["player"], hp=hp, max_hp=hp))


def compile_seeded(engine, deck, scenario, seed, policy):
    if policy == "legacy" and engine is not Replay:
        return compile_replay(engine, deck, scenario, "seeded", seed)
    opening = list(instances(deck, engine.catalog))
    Random(seed).shuffle(opening)
    target_rng, shuffle_rng = Random(seed + 9400), Random(seed + 40000)

    def choose(kind, candidates, replay):
        if kind in ("draw_insert", "lightning_target"):
            return target_rng.choice(candidates)
        return choices(kind, candidates, replay)

    options = {} if engine is Replay else {"choose": choose}
    replay = engine(deck, scenario, opening, [], shuffle_provider=lambda pile: discard_order(pile, shuffle_rng),
                    **options)
    turns = []
    select = (getattr(engine, "greedy", greedy_ironclad)
              if policy in ("legacy", "greedy") else search)
    while replay.status == "ongoing" and replay.turn < scenario["horizon"]:
        replay.start()
        actions = []
        while replay.status == "ongoing" and (action := select(replay)):
            require(len(actions) < 100, "Policy exceeded action ceiling")
            replay.play(action)
            actions.append(action)
        replay.end()
        turns.append(actions)
    trace = dict(METADATA, deck=deck["id"], character=deck["character"], tier=deck["tier"],
                 scenario=scenario["id"], hp_profile=scenario["hp_profile"], seed=seed,
                 strategy=policy, draw="seeded", evidence="ESTIMATED", draw_pile=opening,
                 reshuffles=replay.used_shuffles, decisions=getattr(replay, "used_decisions", []), turns=turns)
    result = verify_ironclad(deck, scenario, trace) if engine is Replay else verify(engine, deck, scenario, trace)
    require(replay.result() == result, "Replay verification mismatch")
    return trace, result


def stats(values):
    values = sorted(value for value in values if type(value) in (int, float))

    def percentile(q):
        index = (len(values) - 1) * q
        lower = int(index)
        upper = min(lower + 1, len(values) - 1)
        return round(values[lower] + (index - lower) * (values[upper] - values[lower]), 2)

    n = len(values)
    return dict(n=n, median=median(values) if n else None,
                p10=percentile(.1) if n >= 10 else None, p90=percentile(.9) if n >= 10 else None)


def aggregate(rows):
    totals = {key: stats(row["totals"][key] for row in rows) for key in rows[0]["totals"]}
    milestones = {key: dict(stats(row["damage_milestones"][key] for row in rows),
                            missing=dict(Counter(row["milestone_reasons"][key] for row in rows
                                                 if key in row["milestone_reasons"])))
                  for key in rows[0]["damage_milestones"]}
    return dict(n=len(rows), termination=dict(Counter(row["termination"] for row in rows)),
                totals=totals, damage_milestones=milestones, kill_turn=stats(row["kill_turn"] for row in rows),
                peak_turn_damage=stats(row["peak_turn_damage"] for row in rows),
                peak_hit_damage=stats(row["peak_hit_damage"] for row in rows),
                observed_peak_turn_damage=max(row["peak_turn_damage"] for row in rows),
                observed_peak_hit_damage=max(row["peak_hit_damage"] for row in rows))


def paired_summary(pairs):
    buckets = defaultdict(list)
    for character, scenario, old, new in pairs:
        buckets[character, "all"].append((old, new))
        buckets[character, scenario].append((old, new))
    summary = []
    for (character, scenario), rows in sorted(buckets.items()):
        totals = {field: stats(new["totals"][field] - old["totals"][field] for old, new in rows)
                  for field in ("actual_hp_damage", "doom_executed_hp", "effective_block", "net_hp_lost",
                                "self_hp_loss", "energy_waste", "setup_energy")}
        dominances = Counter()
        grade = {"defeat": 0, "horizon": 1, "victory": 2}
        for old, new in rows:
            def outcomes(row):
                total = row["totals"]
                return (grade[row["termination"]], -(row["kill_turn"] or 0),
                        total["actual_hp_damage"] + total["doom_executed_hp"], -total["net_hp_lost"])
            # Kill timing is compared only when both won.
            a, b = outcomes(old), outcomes(new)
            if old["kill_turn"] is None or new["kill_turn"] is None:
                a, b = a[:1] + a[2:], b[:1] + b[2:]
            if a == b:
                dominances["tie"] += 1
            elif all(x >= y for x, y in zip(b, a)):
                dominances["search"] += 1
            elif all(x <= y for x, y in zip(b, a)):
                dominances["legacy"] += 1
            else:
                dominances["mixed"] += 1
        summary.append(dict(character=character, scenario=scenario, n=len(rows), deltas=totals,
                            dominance=dict(dominances), legacy_termination=dict(Counter(a["termination"] for a, _ in rows)),
                            search_termination=dict(Counter(b["termination"] for _, b in rows))))
    return summary


def main():
    ironclad = read(LIBRARY / "ironclad-benchmark.json")
    decks = [dict(deck, character="ironclad", tier="A") for deck in ironclad["decks"]]
    fixtures = [dict(row, character="ironclad", tier="A", input="ironclad/" + row["input"],
                     result="ironclad/" + row["result"]) for row in ironclad["replays"]]
    for character in CHARACTERS:
        prior = read(OUTPUT / f"{character}-benchmark.json")
        decks.extend(prior["decks"])
        fixtures.extend(prior["replays"])
    scenarios = ironclad["scenarios"]
    starters, pools = {}, {}
    for character in ENGINES:
        source = ROOT / "data/vanilla" / character
        starters[character] = read(source / "starter_deck.json")
        pools[character] = {row["id"]: row for row in read(source / "cards.json")}
    for base in decks[:]:
        if base["stage"] == "early":
            continue
        character = base["character"]
        for tier in ("B", "C") if base["stage"] == "late" else ("B",):
            decks.append(developed(base, tier, starters[character], pools[character]))

    groups, pairs = [], []
    for character, engine in ENGINES.items():
        groups_start = len(groups)
        bundles = {}
        for deck in (deck for deck in decks if deck["character"] == character):
            tier, stage = deck["tier"], deck["stage"]
            if tier == "A" and stage != "mid":
                continue
            instances(deck, engine.catalog)
            for scenario in scenarios:
                for profile in ("normalized", "native"):
                    active = scenario_with_hp(scenario, starters[character], profile)
                    policies = ("legacy", "search") if tier == "A" and profile == "normalized" else ("search",)
                    for policy in policies:
                        seeds = SEEDS if stage == "mid" else PILOT_SEEDS
                        key = f"{deck['id']}/{scenario['id']}/{profile}/{policy}"
                        payload = []
                        for seed in seeds:
                            shared = f"{deck['id']}/{scenario['id']}/normalized/{policy}"
                            if profile == "native" and active["player"] == scenario["player"]:
                                entry = bundles[shared][len(payload)]
                                trace = dict(entry["trace"], hp_profile=profile)
                                row = entry["metrics"]
                            else:
                                trace, result = compile_seeded(engine, deck, active, seed, policy)
                                trace["hp_profile"] = profile
                                row = normalize(result)
                            payload.append(dict(trace=trace, metrics=row))
                            if tier == "A" and profile == "normalized" and policy == "search":
                                old = bundles[shared.rsplit("/", 1)[0] + "/legacy"][len(payload) - 1]["metrics"]
                                pairs.append((character, scenario["id"], old, row))
                        bundles[key] = payload
                        groups.append(dict(deck=deck["id"], character=character, archetype=deck["archetype"],
                                           stage=stage, tier=tier, scenario=scenario["id"], hp_profile=profile,
                                           player=active["player"], policy=policy, seeds=list(seeds),
                                           bundle=f"phase7/{character}.json", bundle_key=key,
                                           **aggregate([entry["metrics"] for entry in payload])))
        output = OUTPUT / "phase7" / f"{character}.json"
        output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps(bundles, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"{character}: {len(groups) - groups_start} seeded groups, {sum(map(len, bundles.values()))} replay entries", flush=True)

    for row in fixtures:
        metrics = normalize(read(OUTPUT / row["result"]))
        row["normalized_totals"] = metrics["totals"]
        row["hp_profile"] = "normalized"

    report = dict(METADATA, benchmark_schema_version=2, evidence="CALCULATED", decks=decks, replays=fixtures,
                  scenarios=scenarios, seeded_groups=groups, paired_policy=paired_summary(pairs),
                  runtime_validation="UNKNOWN", hp_profiles={"normalized": {key: 80 for key in starters},
                    "native": {key: starter["starting_hp"] for key, starter in starters.items()}},
                  policy_budget=dict(depth=DEPTH, width=WIDTH, simulated_actions=BUDGET),
                  tiers={"A": dict(name="Controlled", status="CALCULATED"),
                         "B": dict(name="Developed", status="CALCULATED"),
                         "C": dict(name="High-roll", status="CALCULATED")},
                  draw_alignment={"plan": {"ironclad": "favorable", "phase6": "core-first"},
                                  "mixed": {"ironclad": "ordinary", "phase6": "mixed"},
                                  "late": {"ironclad": "unfavorable", "phase6": "core-late"}})
    dump(OUTPUT / "vanilla-benchmark.json", report)
    write_report(Path(__file__).with_name("vanilla_report.html"), OUTPUT / "vanilla-benchmark.html", report)


if __name__ == "__main__":
    main()
