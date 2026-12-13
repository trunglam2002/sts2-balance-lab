"""Build, persist and independently verify the Phase 6 reference library."""

import argparse
from collections import Counter
from importlib import import_module
from pathlib import Path
from random import Random

from combat_replay import instances, require
from ironclad_library import dump, write_report
from ironclad_replay import LIBRARY, METADATA, ROOT, read
from vanilla_replay import verify

OUTPUT = LIBRARY.parent
CHARACTERS = ("silent", "defect", "regent", "necrobinder")
VARIATIONS = ("core-first", "mixed", "core-late")
TIERS = {
    "A": dict(name="Controlled", status="CALCULATED", acquisition="Authored rewards, removals and upgrades",
              starting_relic_only=True, base_energy=3),
    "B": dict(name="Developed", status="UNSUPPORTED", acquisition="Declare upgrades, relics and Energy sources"),
    "C": dict(name="High-roll", status="UNSUPPORTED", acquisition="Declare rare cards, relics and setup gates"),
}
TURN_FIELDS = ("turn", "damage", "cumulative_damage", "block_gained", "block_before_enemy",
               "effective_block", "hp_lost", "net_hp_lost", "setup_energy", "setup_cards",
               "energy_spent", "energy_wasted", "executed_hp", "generated", "consumed")


def build_decks(character, engine):
    manifest = read(ROOT / "data/manifest.json")
    require(manifest["scope"] == METADATA["scope"] and manifest["game_version"] == METADATA["game_version"]
            and manifest["build_id"] == str(METADATA["steam_build"]), "Pinned pool version mismatch")
    data = ROOT / "data/vanilla" / character
    starter = read(data / "starter_deck.json")
    pool = {row["id"]: row for row in read(data / "cards.json")}
    original = Counter(starter["cards"])
    recipes = read(Path(__file__).with_name("vanilla_decks.json"))[character]
    for archetype, fixture in recipes.items():
        early, mid, late = fixture["packages"]
        for stage, package, trim in zip(("early", "mid", "late"), (early, mid, late), (0, 1, 2)):
            counts = Counter((id, 0) for id in starter["cards"])
            counts[f"STRIKE_{character.upper()}", 0] -= trim
            counts.update((token.rstrip("+"), int(token.endswith("+"))) for token in package.split())
            require(all(id in pool and not pool[id]["multiplayer_only"] for id, _ in counts), "Invalid solo card")
            for id, level in counts:
                registered = engine.catalog[id, level]
                require(registered.type == pool[id]["type"] and
                        engine.catalog[id, 0].cost == pool[id]["cost"], f"Pinned data mismatch: {id}")
            totals = Counter()
            for (id, _), amount in counts.items():
                totals[id] += amount
            added = totals - original
            rarities = Counter()
            for id, amount in added.items():
                rarities[pool[id]["rarity"]] += amount
            yield dict(METADATA, id=f"{character}-{archetype}-{stage}", character=character, tier="A",
                       archetype=archetype, stage=stage, evidence="ESTIMATED", frequency="UNKNOWN",
                       cards=[dict(id=id, count=amount, upgrade=level)
                              for (id, level), amount in counts.items() if amount],
                       core_cards=sorted({token.rstrip("+") for token in package.split()}),
                       gameplay_strategy=fixture["strategy"], trade_offs=fixture["tradeoff"],
                       starting_relic=starter["relics"][0], additional_relics=[], base_energy=starter["max_energy"],
                       acquisition_assumptions=dict(added=dict(added), removed=dict(original - totals),
                           added_by_rarity=dict(rarities),
                           upgrade_budget=sum(n for (_, level), n in counts.items() if level),
                           offer_rates="UNKNOWN", upgrade_sources="UNKNOWN"))


def compile_replay(engine, deck, scenario, variation, seed):
    cards = instances(deck, engine.catalog)
    rng = Random(seed)
    opening = list(cards)
    rng.shuffle(opening)
    core = set(deck["core_cards"])
    if variation not in ("mixed", "seeded"):
        opening.sort(key=lambda key: (cards[key].id in core) == (variation == "core-late"))
    target_rng = Random(seed + 9400)
    shuffle_rng = Random(seed + 40000)

    def shuffle(discard):
        order = sorted(discard)
        shuffle_rng.shuffle(order)
        return order

    def choose(kind, candidates, replay):
        if kind in ("draw_insert", "lightning_target"):
            return target_rng.choice(candidates)
        if kind == "discard":
            return max(candidates, key=lambda key: ("sly" in replay.cards[key].keywords,
                                                   replay.cards[key].id not in core,
                                                   replay.cards[key].cost))
        return max(candidates, key=lambda key: score(replay, key))

    replay = engine(deck, scenario, opening, [], choose=choose, shuffle_provider=shuffle)
    turns = []
    while replay.status == "ongoing" and replay.turn < scenario["horizon"]:
        replay.start()
        actions = []
        while replay.status == "ongoing":
            options = [key for key in replay.zones["hand"] if replay.playable(key)]
            if not options:
                break
            key = max(options, key=lambda item: score(replay, item))
            if score(replay, key) <= 0:
                break
            model = replay.cards[key]
            action = dict(card=key)
            if model.target == "single":
                action["target"] = select_target(replay, model.id)
            replay.play(action)
            actions.append(action)
            require(len(actions) <= 100, "Policy exceeded action ceiling")
        turns.append(actions)
        replay.end()
    trace = dict(METADATA, deck=deck["id"], character=deck["character"], tier=deck["tier"],
                 scenario=scenario["id"], draw=variation, strategy="package-policy", seed=seed,
                 evidence="ESTIMATED", draw_pile=opening, reshuffles=replay.used_shuffles,
                 decisions=replay.used_decisions, turns=turns)
    result = verify(engine, deck, scenario, trace)
    require(result == replay.result(), "Recorded replay differs from compiled replay")
    return trace, result


def select_target(replay, card):
    enemies = replay.living()
    if card in {"DEADLY_POISON", "POISONED_STAB", "SCOURGE"}:
        return max(enemies, key=lambda key: replay.e[key]["hp"] - replay.e[key].get("doom", 0))
    return min(enemies, key=lambda key: replay.e[key]["hp"] + replay.e[key]["block"])


def score(replay, key):
    model = replay.cards[key]
    effects = {effect[0]: effect[1:] for effect in model.effects}
    incoming = sum(sum(replay.e[target]["intents"][replay.turn - 1]["hits"]) for target in replay.living())
    needed = max(0, incoming - replay.block)
    score = 8 if model.id in replay.deck["core_cards"] else 1
    if model.type == "Power":
        score += 17 if replay.turn < replay.scenario["horizon"] else -6
    score += 3 * min(effects.get("block", (0,))[0], needed)
    score += min(effects.get("hit", (0,))[0], 16)
    if model.target == "all" and len(replay.living()) > 1:
        score += 6
    if model.cost == 0:
        score += 10
    if effects.get("draw") and len(replay.zones["hand"]) < 8:
        score += 6
    if "energy" in effects:
        score += 20
    if "sly" in model.keywords:
        score -= 30
    if model.id.startswith("DEFEND_") and not needed:
        return 0
    if model.id == "DEBRIS":
        return 0
    return score + replay.policy_score(key, effects, needed)


def build_character(character, scenarios):
    engine = getattr(import_module(f"{character}_mechanics"), character.title())
    decks = list(build_decks(character, engine))
    summaries = []
    for deck in decks:
        output = OUTPUT / character
        dump(output / "decks" / f"{deck['id']}.json", deck)
        for scenario in scenarios:
            for seed, variation in enumerate(VARIATIONS, start=6040):
                trace, result = compile_replay(engine, deck, scenario, variation, seed)
                id = f"{deck['id']}-{scenario['id']}-{variation}"
                dump(output / "replays" / f"{id}.json", trace)
                result.update(METADATA, id=id, deck=deck["id"], character=character, tier="A",
                              scenario=scenario["id"], draw=variation, strategy=trace["strategy"],
                              risk_and_trade_off=deck["trade_offs"], input=f"../replays/{id}.json")
                dump(output / "results" / f"{id}.json", result)
                summaries.append({**result, "turns": [{field: row[field] for field in TURN_FIELDS}
                                                       for row in result["turns"]],
                                  "input": f"{character}/replays/{id}.json",
                                  "result": f"{character}/results/{id}.json"})
    report = dict(METADATA, evidence="CALCULATED", character=character, tiers=TIERS,
                  decks=decks, scenarios=scenarios, replays=summaries)
    dump(OUTPUT / f"{character}-benchmark.json", report)
    print(f"{character}: {len(decks)} decks, {len(summaries)} replay/result pairs verified")
    return report


def render_unified(ironclad):
    # Keep the legacy builder available without replacing an existing Phase 7
    # dashboard with a fixture-only report.
    output = OUTPUT / "vanilla-benchmark.json"
    if output.exists() and read(output).get("benchmark_schema_version") == 2:
        print("Phase 7 dashboard present. Refresh it with scripts/vanilla_calibration.py.")
        return
    decks = [dict(deck, character="ironclad", tier="A") for deck in ironclad["decks"]]
    replays = [dict(row, character="ironclad", tier="A", input="ironclad/" + row["input"],
                    result="ironclad/" + row["result"]) for row in ironclad["replays"]]
    for character in CHARACTERS:
        report = read(OUTPUT / f"{character}-benchmark.json")
        decks.extend(report["decks"])
        replays.extend(report["replays"])
    report = dict(METADATA, evidence="CALCULATED", tiers=TIERS, decks=decks, replays=replays,
                  scenarios=ironclad["scenarios"], draw_alignment={
                      "plan": {"ironclad": "favorable", "phase6": "core-first"},
                      "mixed": {"ironclad": "ordinary", "phase6": "mixed"},
                      "late": {"ironclad": "unfavorable", "phase6": "core-late"}})
    dump(output, report)
    write_report(Path(__file__).with_name("vanilla_report.html"), OUTPUT / "vanilla-benchmark.html", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("character", choices=(*CHARACTERS, "all", "unified"))
    args = parser.parse_args()
    ironclad = read(LIBRARY / "ironclad-benchmark.json")
    if args.character != "unified":
        for character in CHARACTERS if args.character == "all" else (args.character,):
            build_character(character, ironclad["scenarios"])
    if args.character in ("unified", "all"):
        render_unified(ironclad)


if __name__ == "__main__":
    main()

