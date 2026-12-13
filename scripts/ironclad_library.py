"""Build the checked-in Phase 5 library from explicit authored turn plans."""

import argparse
from collections import Counter
import html
import json
from pathlib import Path
from random import Random

from ironclad_cards import ALIASES, CARDS
from ironclad_replay import LIBRARY, METADATA, ROOT, Replay, instances, read, require, verify

# Roles, strategy, prerequisite and explicit opportunity cost for each package.
ARCHETYPES = {
    "strength": ("i t m", "Set up Inflame or Demon Form, then land Twin Strike after Bash or Uppercut.",
                 "A Strength power and enough attacks to exploit it. Demon Form needs a full turn before payoff.",
                 "Power setup competes with immediate damage and Block. Multi-hit pays off when Strength is online."),
    "exhaust": ("f x a k", "Establish Feel No Pain, then Exhaust expendable cards before Ashen Strike.",
                "Keep disposable non-Attacks for Second Wind. Burning Pact selects a card before drawing.",
                "Exhaust makes the cycle thinner and can permanently remove needed Block or unplayed Powers."),
    "hp-loss": ("v l h z", "Play Rupture before controlled self-damage, then spend extra Energy and follow with Spite.",
                "Rupture needs a separate HP-loss card. Spite needs HP loss during the current player turn.",
                "Extra Energy and Strength consume HP even behind Block. Burning Blood only pays on victory."),
    "block": ("j y n c", "Build Block before Body Slam, using Taunt for Vulnerable and Barricade for carry when available.",
              "Draw Body Slam with Block, or play Barricade before a surplus turn.",
              "Incoming hits spend the same Block that Barricade could carry. Body Slam can be weak on a dry hand."),
}

# Remaining starters + explicitly drafted cards. '+' indicates an upgrade.
DECKS = {
    "strength-early": "s s s s d d d d b+ i t w o",
    "strength-mid": "s s s d d d d b+ i+ t+ t w o u r",
    "strength-late": "s s d d d d b+ i+ t+ t+ w o+ u+ r+ m+ p",
    "exhaust-early": "s s s s d d d d b f x a w",
    "exhaust-mid": "s s s d d d d b+ f+ x+ a+ w o k r",
    "exhaust-late": "s s d d d d b+ f+ x+ a+ a+ w o+ k r+ u+",
    "hp-loss-early": "s s s s d d d d b l v h z",
    "hp-loss-mid": "s s s d d d d b+ l+ v+ h+ z+ e w y",
    "hp-loss-late": "s s d d d d b+ l+ v+ h+ h+ z+ e+ w y+ u+",
    "block-early": "s s s s d d d d b j y n w",
    "block-mid": "s s s d d d d b+ j+ y+ n+ w o r y",
    "block-late": "s s d d d d b+ j+ j+ y+ n+ w o r+ c+ u+",
}


def make_decks():
    manifest = read(ROOT / "data/manifest.json")
    require(manifest["scope"] == METADATA["scope"] and manifest["game_version"] == METADATA["game_version"]
            and manifest["build_id"] == str(METADATA["steam_build"]), "Pinned pool version mismatch")
    pool = {card["id"]: card for card in read(ROOT / "data/vanilla/ironclad/cards.json")}
    starter = read(ROOT / "data/vanilla/ironclad/starter_deck.json")
    for key, draft in DECKS.items():
        spellings = draft.split()
        counts = Counter((ALIASES[token[0]], int(token.endswith("+"))) for token in spellings)
        require(all(card_id in pool and not pool[card_id]["multiplayer_only"] for card_id, _ in counts),
                "Card must be in pinned solo pool")
        require(all(CARDS[card_id, level].type == pool[card_id]["type"] for card_id, level in counts),
                "Card type disagrees with database")
        require(all(CARDS[card_id, 0].cost == pool[card_id]["cost"] for card_id, _ in counts),
                "Base cost disagrees with database")
        cards = [dict(id=card_id, count=count, upgrade=level) for (card_id, level), count in counts.items()]
        ids = {row["id"] for row in cards}
        route, stage = key.rsplit("-", 1)
        core_aliases, strategy, setup, risk = ARCHETYPES[route]
        core = [ALIASES[alias] for alias in core_aliases.split() if ALIASES[alias] in ids]
        observed = Counter(ALIASES[token[0]] for token in spellings)
        original = Counter(starter["cards"])
        added, removed = observed - original, original - observed
        rarities = Counter({rarity: sum(n for card, n in added.items() if pool[card]["rarity"] == rarity)
                            for rarity in ("Common", "Uncommon", "Rare")})
        require(observed["BASH"] == original["BASH"], "Every reference deck must retain Bash")
        high_roll = key == "block-late"
        yield dict(METADATA, id=key, archetype=route, stage=stage, source="designer-authored",
                   evidence="ESTIMATED", frequency="UNKNOWN",
                   acquisition_tier="high-roll" if high_roll else "ordinary_reference",
                   cards=cards, base_energy=starter["max_energy"], starting_relic=starter["relics"][0],
                   additional_relics=[], core_cards=core, support_cards=sorted(ids - set(core)),
                   gameplay_strategy=strategy, setup_requirements=setup, trade_offs=risk,
                   acquisition_assumptions=dict(added=dict(added), removed=dict(removed),
                       upgrade_budget=sum(row["count"] for row in cards if row["upgrade"]),
                       added_by_rarity=dict(rarities),
                       note=("Conditional high-roll: draft Barricade and two Body Slams, then upgrade all three."
                             if high_roll else "Assume these rewards, removals and upgrades are obtained by this stage."),
                       route_and_offer_rates="UNKNOWN", upgrade_sources="UNKNOWN"))


def make_scenarios():
    profiles = {
        "frontload": [(52, 0, [[], [7], [9]])],
        "scaling": [(450, 0, [[], [5], [6], [7], [6], [7], [6], [7], [6], [7]])],
        "heavy-hit": [(150, 0, [[12], [24], [8], [30], [16]])],
        "multi-hit": [(150, 0, [[4, 4, 4], [6, 6, 6, 6], [4, 4], [6, 6, 6, 6, 6], [8, 8]])],
        "three-target": [(325, 2, [[5], [6], [6], [7], [7]]),
                         (27, 0, [[3], [], [4], [], [6]]),
                         (36, 3, [[], [4], [4], [6], []])],
    }
    for key, profile in profiles.items():
        enemies = {name: dict(hp=hp, block=block, strength=0, vulnerable=0, weak=0,
                              intents=[dict(hits=hits, block=0) for hits in turns])
                   for name, (hp, block, turns) in zip("ABC", profile)}
        yield dict(METADATA, id=key, kind="synthetic", evidence="ESTIMATED", encounter_id=None,
                   horizon=len(profile[0][2]), player=dict(hp=80, max_hp=80, block=0, powers={}),
                   enemies=enemies, enemy_order=list(enemies),
                   rng_assumptions="Explicit initial and discard permutations per replay. No sampled enemy intents.",
                   damage_rules="Powered attacks apply Strength, then Weak x0.75 and Vulnerable x1.5. With integer Block, truncate Block spent and unblocked HP loss per hit, then cap at remaining HP. Self-loss bypasses Block and attack modifiers.",
                   buff_debuff_rules="No initial powers. Surviving enemy Weak and Vulnerable tick after the enemy side. Enemy Block is replaced by its declared intent Block before attacks.",
                   termination_rules="End on victory, defeat or horizon. Victory stops additional player actions and enemy hits and triggers capped Burning Blood healing. Horizon provides no healing.")


REV = {card_id: alias for alias, card_id in ALIASES.items()}


def label(key):
    card, level, _ = key.split(":")
    return REV[card] + ("+" if level == "1" else "")


def match(hand, spelling):
    key = next((key for key in hand if label(key) == spelling), None)
    require(key is not None, f"{spelling} is outside hand: {' '.join(map(label, hand))}")
    return key


def compile_plan(deck, scenario, plan, *, preview=False):
    cards = instances(deck)
    rng = Random(plan["seed"])
    first = list(cards)
    rng.shuffle(first)
    ordered = []
    for token in plan["opening"].split():
        key = match(first, token)
        ordered.append(key)
        first.remove(key)
    ordered.extend(first)

    def shuffle(discard):
        order = sorted(discard)
        rng.shuffle(order)
        return order

    engine = Replay(deck, scenario, ordered, [], shuffle_provider=shuffle)
    turns = []
    for script in plan["plays"][:scenario["horizon"]]:
        if engine.status != "ongoing":
            break
        engine.start()
        actions = []
        for token in script.split():
            if engine.status != "ongoing":
                break
            option, _, target = token.partition("@")
            card_label, _, choice = option.partition("/")
            try:
                key = match(engine.zones["hand"], card_label)
                card = cards[key]
                action = dict(card=key)
                if (card.type == "Attack" and not card.all_enemies) or card.id == "TAUNT":
                    action["target"] = target or "A"
                elif target:
                    raise ValueError("Target on untargeted card")
                if choice:
                    action["exhaust"] = match([item for item in engine.zones["hand"] if item != key], choice)
                engine.play(action)
                actions.append(action)
            except ValueError as error:
                raise ValueError(f"{deck['id']}/{plan['draw']} T{engine.turn}: {error}") from error
        turns.append(actions)
        engine.end()
    if preview:
        if engine.status != "ongoing":
            return f"{engine.status} T{engine.turn}"
        if engine.turn == scenario["horizon"]:
            return "horizon reached"
        engine.start()
        return " ".join(map(label, engine.zones["hand"])) + f" Â· HP {engine.hp}, Block {engine.block}"
    return dict(METADATA, deck=deck["id"], scenario=scenario["id"], draw=plan["draw"],
                strategy=plan.get("strategy", "package-balanced"), evidence="ESTIMATED",
                authorship="LLM-authored explicit action sequence; instance binding only",
                draw_note=plan["draw_note"], draw_pile=ordered, reshuffles=engine.used_shuffles, turns=turns)


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":") if path.parent.name == "results" else None,
                               indent=None if path.parent.name == "results" else 2) + "\n", encoding="utf-8")


def build(plans):
    decks = {deck["id"]: deck for deck in make_decks()}
    scenarios = {scenario["id"]: scenario for scenario in make_scenarios()}
    for folder, entries in (("decks", decks), ("scenarios", scenarios)):
        for key, item in entries.items():
            dump(LIBRARY / folder / f"{key}.json", item)
    summaries = []
    for plan in plans:
        deck = decks[plan["deck"]]
        for profile in plan.get("scenarios", scenarios):
            scenario = scenarios[profile]
            trace = compile_plan(deck, scenario, plan)
            result = verify(deck, scenario, trace)
            key = "-".join((deck["id"], profile, plan["draw"], trace["strategy"]))
            dump(LIBRARY / "replays" / f"{key}.json", trace)
            result.update(METADATA, id=key, deck=deck["id"], scenario=profile, draw=plan["draw"],
                          strategy=trace["strategy"], risk_and_trade_off=deck["trade_offs"],
                          input=f"../replays/{key}.json")
            dump(LIBRARY / "results" / f"{key}.json", result)
            summary = {field: value for field, value in result.items() if field != "turns"}
            summary["turns"] = [{field: row[field] for field in
                                 ("turn", "damage", "cumulative_damage", "block_gained", "block_before_enemy",
                                  "effective_block", "hp_lost", "self_hp_lost", "hp_recovered")}
                                for row in result["turns"]]
            summary["result"] = f"results/{key}.json"
            summary["input"] = f"replays/{key}.json"
            summaries.append(summary)
    report = dict(METADATA, evidence="CALCULATED", decks=list(decks.values()),
                  scenarios=list(scenarios.values()), replays=summaries,
                  interpretation="Controlled designer decks and conditional traces. Run prevalence and expected values are UNKNOWN.")
    dump(LIBRARY / "ironclad-benchmark.json", report)
    write_report(Path(__file__).with_name("ironclad_report.html"), LIBRARY / "ironclad-benchmark.html", report)


def write_report(template_path, output, report):
    template = template_path.read_text(encoding="utf-8-sig")
    payload = json.dumps(report, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    output.write_text(template.replace("BENCHMARK_PAYLOAD", payload), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="Show next opening hands for draft plans")
    parser.add_argument("--verify", type=Path, help="Check a published replay and print its summary")
    args = parser.parse_args()
    if args.verify:
        trace = read(args.verify)
        deck = read(LIBRARY / "decks" / f"{trace['deck']}.json")
        scenario = read(LIBRARY / "scenarios" / f"{trace['scenario']}.json")
        result = verify(deck, scenario, trace)
        print(json.dumps({key: value for key, value in result.items() if key != "turns"}, indent=2))
        return
    plans = read(LIBRARY / "replays" / "authored-plans.json")
    if args.preview:
        decks = {deck["id"]: deck for deck in make_decks()}
        profiles = {scenario["id"]: scenario for scenario in make_scenarios()}
        for number, plan in enumerate(plans, 1):
            try:
                profile = profiles[plan.get("scenarios", ["scaling"])[0]]
                hand = compile_plan(decks[plan["deck"]], profile, plan, preview=True)
                print(number, plan["deck"], plan["draw"], hand)
            except ValueError as error:
                print(number, error)
        return
    build(plans)


if __name__ == "__main__":
    main()
