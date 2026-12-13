"""Bounded, visible-state action selection for the existing replay engines."""

from copy import copy
from itertools import count

from ironclad_cards import Card as IroncladCard
from vanilla_library import score

DEPTH = 3
WIDTH = 3
BUDGET = 30


def card_priority(replay, key):
    card = replay.cards[key]
    if not isinstance(card, IroncladCard):
        return score(replay, key)
    incoming = sum(sum(enemy["intents"][replay.turn - 1]["hits"])
                   for enemy in replay.e.values() if enemy["hp"])
    needed = max(0, incoming - replay.block)
    return (1 + 7 * (card.id in replay.deck["core_cards"]) + min(card.damage, 16)
            + 3 * min(needed, card.block) + 10 * (card.cost == 0)
            + 6 * bool(card.draw) + 20 * bool(card.energy)
            + (17 if replay.turn < replay.scenario["horizon"] else -6) * (card.type == "Power")
            - 3 * card.hp)


def choices(kind, candidates, replay):
    """Choose from currently visible cards. Random events use a separate provider."""
    if hasattr(replay, "policy_choice"):
        return replay.policy_choice(kind, candidates)

    def priority(key):
        card = replay.cards[key]
        return ("sly" in getattr(card, "keywords", ()), card_priority(replay, key))

    if kind in ("discard", "exhaust"):
        return max(candidates, key=lambda key: (priority(key)[0], -priority(key)[1]))
    return max(candidates, key=lambda key: priority(key)[1])


def actions(replay):
    if hasattr(replay, "policy_actions"):
        yield from replay.policy_actions()
        return
    seen = set()
    for key in replay.zones["hand"]:
        card = replay.cards[key]
        ironclad = isinstance(card, IroncladCard)
        playable = card.cost <= replay.energy if ironclad else replay.playable(key)
        if not playable or card in seen:
            continue
        seen.add(card)
        single = ((card.type == "Attack" or card.id == "TAUNT") and not card.all_enemies
                  if ironclad else card.target == "single")
        targets = [name for name, enemy in replay.e.items() if enemy["hp"]] if single else [None]
        for target in targets:
            action = {"card": key}
            if target is not None:
                action["target"] = target
            if card.id == "BURNING_PACT":
                candidates = [item for item in replay.zones["hand"] if item != key]
                if candidates:
                    action["exhaust"] = choices("exhaust", candidates, replay)
            yield action


def greedy_ironclad(replay):
    viable = list(actions(replay))
    if not viable:
        return None
    best = max(viable, key=lambda action: (
        card_priority(replay, action["card"]),
        -sum(replay.e[action["target"]][field] for field in ("hp", "block"))
        if "target" in action else 0))
    card = replay.cards[best["card"]]
    if card.id == "DEFEND_IRONCLAD" and card_priority(replay, best["card"]) == 1:
        viable = [action for action in viable if action["card"] != best["card"]]
        # Identical Defends are already deduplicated.
        best = max(viable, key=lambda action: card_priority(replay, action["card"]), default=None)
    return best if best and card_priority(replay, best["card"]) > 0 else None


def discard_order(pile, rng):
    order = sorted(pile)
    rng.shuffle(order)
    return order


def fork(replay):
    """Copy mutable combat state, exposing only draw pile membership to projections."""
    trial = copy(replay)
    for name in ("cards", "metrics", "p", "generated", "consumed", "state", "delayed",
                 "orbs", "played", "used_decisions", "used_shuffles"):
        if hasattr(trial, name):
            setattr(trial, name, getattr(trial, name).copy())
    trial.zones = {zone: sorted(pile) if zone == "draw" else pile.copy()
                   for zone, pile in replay.zones.items()}
    trial.e = {key: enemy.copy() for key, enemy in replay.e.items()}
    trial.rows = replay.rows.copy()
    trial.events = []
    trial.snapshot = dict
    trial.event = lambda *args, **kwargs: None
    trial.reshuffles = iter(())
    trial.shuffle_provider = None
    if hasattr(trial, "choose"):
        trial.next_instance = count(-len(trial.cards) - 1, -1)
        trial.decisions = iter(())
        trial.choose = lambda kind, candidates, model: (
            candidates[0] if kind in ("lightning_target", "draw_insert") else choices(kind, candidates, model))

    if hasattr(replay, "copy_policy_state"):
        replay.copy_policy_state(trial)

    def draw(count):
        available = len(trial.zones["draw"]) + len(trial.zones["discard"])
        revealed = min(count, 10 - len(trial.zones["hand"]), available)
        trial.draw_opportunity += revealed
        if hasattr(trial, "project_draw"):
            trial.project_draw(revealed)
        # Speedster's trigger is independent of card identity.
        for _ in range(revealed):
            if getattr(trial, "character", "") == "silent" and trial.p["speedster"]:
                trial.after_draw(None)

    trial.draw_opportunity = replay.__dict__.get("draw_opportunity", 0)
    trial.draw = draw
    return trial


def utility(replay):
    end = fork(replay)
    end.end()
    if end.status == "defeat":
        return -10000 + end.metrics["damage"]
    if end.status == "victory":
        return 10000 + 2.5 * end.hp - 0.1 * end.metrics["energy_spent"]
    metrics = end.metrics
    # Remaining life and synthetic horizon discount speculative scaling. Enemy
    # health is capped in the projection, including actual Doom executions.
    life = sum(enemy["hp"] for enemy in end.e.values())
    runway = min(3, end.scenario["horizon"] - end.turn, life / 27)
    powers = sum(max(0, amount) * {"strength": 1.5, "demon_form": 2.0, "focus": 1.8,
                 "dexterity": 1.4}.get(name, 1.1)
                 for name, amount in end.p.items() if name not in ("weak", "vulnerable"))
    state = getattr(end, "state", {})
    resources = (0.75 * state.get("stars", 0) + 0.33 * state.get("forge", 0)
                 + 0.30 * state.get("osty_hp", 0) + 0.2 * state.get("claw_bonus", 0)
                 + len(getattr(end, "orbs", ())))
    if hasattr(end, "policy_value"):
        resources += end.policy_value()
    debuffs = sum(0.20 * min(enemy["hp"], enemy.get("doom", 0))
                  + 0.36 * min(enemy["hp"], enemy.get("poison", 0))
                  + 1.5 * bool(enemy["vulnerable"]) + 0.8 * bool(enemy["weak"])
                  for enemy in end.e.values() if enemy["hp"])
    draw = min(3, replay.draw_opportunity) * min(3, replay.energy) * 1.5
    return (metrics["damage"] + metrics.get("executed_hp", 0)
            + 2.5 * end.hp - 0.5 * metrics["self_hp_lost"]
            + runway * (powers + resources + debuffs + (0.35 * end.block if end.keep_block() else 0))
            + draw - 0.05 * metrics["energy_spent"])


def search(replay):
    """Evaluate stopping and a beam of at most BUDGET actions per decision."""
    root = fork(replay)
    best_value, best = utility(root), None
    beam = [(root, None)]
    evaluations = 0
    for _ in range(DEPTH):
        frontier = []
        for state, first in beam:
            for action in actions(state):
                child = fork(state)
                child.play(action)
                evaluations += 1
                value = utility(child)
                initial = first or action
                if value > best_value:
                    best_value, best = value, initial
                if child.status == "ongoing" and not child.draw_opportunity:
                    frontier.append((value, child, initial))
                if evaluations >= BUDGET:
                    return best
        beam = [(state, first) for _, state, first in
                sorted(frontier, key=lambda item: item[0], reverse=True)[:WIDTH]]
        if not beam:
            break
    return best
