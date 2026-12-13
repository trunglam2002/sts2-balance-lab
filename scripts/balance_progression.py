"""Validate authored combat traces and matched comparison budgets."""
from collections import Counter

from balance_ledger import integer, ledger, quantities
from update import UNKNOWN


def progression(case):
    """Calculate a trace with one target and explicitly ordered shuffles."""
    turns = case["turns"]
    if not isinstance(turns, list) or not 1 <= len(turns) <= 10:
        raise ValueError("Supply between one and ten turns.")
    horizon = integer(case.get("horizon", len(turns)), "horizon")
    if not len(turns) <= horizon <= 10:
        raise ValueError("Horizon must cover the authored turns and be at most ten.")
    budget = case["comparison_budget"]
    for field in ("game_version", "scope", "stage", "roll", "enemy_profile"):
        if not isinstance(budget.get(field), str) or not budget[field].strip():
            raise ValueError(f"Comparison budget requires {field}.")
    for field in ("base_energy", "upgrades", "rares", "relics", "prior_setup_energy", "prior_setup_turns"):
        integer(budget[field], field)
    deck = case["deck"]
    draw_pile = list(case["draw_pile"])
    if not deck or any(not isinstance(card, str) or not card.strip() for card in deck):
        raise ValueError("Deck requires nonempty card instance IDs.")
    if len(set(deck)) != len(deck) or Counter(draw_pile) != Counter(deck):
        raise ValueError("Initial draw pile must contain each deck instance exactly once.")
    if budget["prior_setup_turns"] or budget["prior_setup_energy"]:
        raise ValueError("Put setup in the authored turns so it appears in the trace.")
    state = dict(quantities(case.get("initial", {}), "initial"))
    caps = quantities(case.get("caps", {}), "caps")
    if any(state.get(resource, 0) > cap for resource, cap in caps.items()):
        raise ValueError("Initial resource exceeds its cap.")
    enemy_hp = integer(case["enemy_hp"], "enemy_hp")
    player_hp = integer(case["player_hp"], "player_hp")
    if not enemy_hp or not player_hp:
        raise ValueError("Both participants must start alive.")
    if any(case.get(key) and case[key] not in state for key in ("mitigation_resource", "carry_resource")):
        raise ValueError("Declare the initial mitigation/carry resource.")
    discard, exhausted, powers, hand = [], [], [], []
    shuffles = iter(case.get("reshuffles", []))
    rows = []
    cumulative = 0
    status = "CALCULATED"
    gap = case.get("missing_turns_reason")

    def draw(count):
        for _ in range(integer(count, "draw")):
            if not draw_pile:
                if not discard:
                    break
                order = next(shuffles, None)
                if order is None:
                    raise Unresolved("Missing discard reshuffle order.")
                if Counter(order) != Counter(discard):
                    raise ValueError("Reshuffle must be a permutation of the current discard pile.")
                draw_pile.extend(order)
                discard.clear()
            if len(hand) >= 10:
                raise Unresolved("Draw would exceed the supported hand size.")
            hand.append(draw_pile.pop(0))

    for number, turn in enumerate(turns, 1):
        if enemy_hp <= 0 or player_hp <= 0:
            raise ValueError("Authored turns continue after combat ended.")
        if turn.get("unknown"):
            gap = turn["unknown"]
            break
        start = dict(state)
        state["energy"] = budget["base_energy"]
        damage = block_gain = drawn = energy_spent = setup_energy = 0
        generated, consumed = Counter(), Counter()
        actions = []
        try:
            draw(turn["draw"])
            drawn = len(hand)
            opening_hand = list(hand)
            action_count = len(turn["actions"])
            for index, action in enumerate([*turn["actions"], *turn.get("end_steps", [])]):
                card = action.get("card")
                if index >= action_count and card is not None:
                    raise ValueError("End steps cannot play cards.")
                if enemy_hp <= 0 and index >= action_count:
                    break
                if card is not None:
                    if enemy_hp <= 0 or card not in hand:
                        raise ValueError(f"Turn {number}: {card} cannot be played from the current hand.")
                    hand.remove(card)
                elif index < action_count:
                    raise ValueError("Player actions require a card instance.")
                result = ledger({**budget, "name": case["name"], "initial": state,
                                 "caps": caps, "steps": [action]})
                if result["status"] == "INFEASIBLE":
                    raise ValueError(f"Turn {number}: unaffordable action {action['label']}.")
                if not result["complete"]:
                    raise Unresolved(f"Turn {number}: unresolved effect {action['label']}.")
                if result["status"] == "ESTIMATED":
                    status = "ESTIMATED"
                state = result["final"]
                applied = result["steps"][0]
                hit = applied["metrics"].get("damage", 0)
                if card is None and (hit or action.get("draw")):
                    raise ValueError("End steps support resources and Block, not damage or draw.")
                dealt = min(enemy_hp, hit)
                enemy_hp -= dealt
                damage += dealt
                block_gain += state.get("block", 0) - applied["before"].get("block", 0) + applied["spend"].get("block", 0)
                spent = applied["spend"].get("energy", 0)
                energy_spent += spent
                if action.get("setup"):
                    setup_energy += spent
                for resource, amount in applied["spend"].items():
                    consumed[resource] += amount
                for resource in applied["gain"]:
                    generated[resource] += state[resource] - applied["before"][resource] + applied["spend"].get(resource, 0)
                if card is not None:
                    count = len(hand)
                    if enemy_hp > 0:
                        draw(action.get("draw", 0))
                    drawn += len(hand) - count
                    {"discard": discard, "exhaust": exhausted, "power": powers}[action["destination"]].append(card)
                actions.append({**applied, "card": card, "hp_damage": dealt, "setup": bool(action.get("setup"))})
        except Unresolved as error:
            gap = str(error)
            break
        hp_loss = 0
        block_before_enemy = state.get("block", 0)
        events = []
        if enemy_hp > 0:
            mitigation = state.get(case.get("mitigation_resource"), 0)
            if "mitigation_cap" in case:
                mitigation = min(mitigation, integer(case["mitigation_cap"], "mitigation_cap"))
            for raw in turn["enemy_hits"]:
                blocked = min(state.get("block", 0), integer(raw, "enemy hit"))
                state["block"] = state.get("block", 0) - blocked
                lost = min(player_hp, max(0, raw - blocked - mitigation))
                player_hp -= lost
                hp_loss += lost
                events.append({"raw": raw, "blocked": blocked, "hp_loss": lost})
                if player_hp == 0:
                    break
        state["block"] = min(state.get("block", 0), state.get(case.get("carry_resource"), 0))
        discard.extend(hand)
        hand.clear()
        cumulative += damage
        rows.append({"turn": number, "status": status, "opening_hand": opening_hand, "draw": drawn,
                     "damage": damage, "cumulative_damage": cumulative, "block_gained": block_gain,
                     "block_before_enemy": block_before_enemy, "hp_loss": hp_loss, "player_hp": player_hp,
                     "enemy_hp": enemy_hp, "energy_spent": energy_spent, "energy_left": state["energy"],
                     "setup_energy": setup_energy, "generated": dict(generated), "consumed": dict(consumed),
                     "start": start, "end": dict(state), "actions": actions, "enemy_events": events,
                     "zones": {"draw": list(draw_pile), "discard": list(discard),
                               "exhaust": list(exhausted), "powers": list(powers)}})

    for number in range(len(rows) + 1, horizon + 1):
        rows.append({"turn": number, "status": UNKNOWN,
                     "reason": ("Combat ended." if enemy_hp <= 0 or player_hp <= 0
                                else gap or "No authored turn with a continuous draw and resource state.")})
    return {"name": case["name"], "budget": {**budget, "deck_size": len(deck), "horizon": horizon,
            "starting_enemy_hp": case["enemy_hp"], "hand_draw": [t.get("draw") for t in turns],
            "enemy_hits": [t.get("enemy_hits") for t in turns]},
            "status": UNKNOWN if any(row["status"] == UNKNOWN for row in rows) else status,
            "assumptions": case.get("assumptions", []), "turns": rows}


class Unresolved(Exception):
    """A missing assumption prevents further calculation."""


def compare(left, right):
    """Check declared budgets before showing paired outputs."""
    names = left["budget"].keys() | right["budget"].keys()
    mismatches = sorted(key for key in names if left["budget"].get(key) != right["budget"].get(key))
    pairs = []
    for a, b in zip(left["turns"], right["turns"]):
        if mismatches or UNKNOWN in (a["status"], b["status"]):
            break
        pairs.append({"turn": a["turn"], "left": a, "right": b})
    def setup_schedule(side):
        return [(row[side]["turn"], row[side]["setup_energy"]) for row in pairs
                if any(step["setup"] for step in row[side]["actions"])]

    same_setup = setup_schedule("left") == setup_schedule("right")
    status = UNKNOWN if mismatches or not pairs else ("PAIRED_PREFIX" if same_setup else "SETUP_UNMATCHED")
    return {"left": left, "right": right, "status": status,
            "budget_mismatches": mismatches, "paired_turns": len(pairs),
            "setup_matched": same_setup,
            "setup_energy_left": sum(row["left"]["setup_energy"] for row in pairs),
            "setup_energy_right": sum(row["right"]["setup_energy"] for row in pairs),
            "interpretation": "Authored traces only. Confirm functional archetype alignment and setup effects separately."}
