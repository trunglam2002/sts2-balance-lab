"""Shared deterministic combat, zones, event ledger and result metrics."""

from collections import Counter
from copy import deepcopy

# Source: data/shared/relics.json, pinned Solo build 26655341.
BENCHMARK_RELICS = frozenset({"ANCHOR", "BAG_OF_PREPARATION", "ECTOPLASM", "LANTERN", "VAJRA"})

def require(condition, message):
    if not condition:
        raise ValueError(message)


def instances(deck, catalog):
    cards = {}
    for row in deck["cards"]:
        card_id, count, level = row["id"], row["count"], row["upgrade"]
        require(type(count) is int and count > 0, "Invalid card count")
        require(type(level) is int and level in (0, 1), "Invalid upgrade level")
        if (card_id, level) not in catalog:
            raise NotImplementedError(f"UNSUPPORTED card: {card_id}")
        for copy in range(1, count + 1):
            key = f"{card_id}:{level}:{copy}"
            require(key not in cards, f"Duplicate deck row for {key}")
            cards[key] = catalog[card_id, level]
    require(bool(cards), "Empty deck")
    return cards


class CombatReplay:
    def __init__(self, deck, scenario, draw_order, reshuffles, *, card_models, shuffle_provider=None):
        require(scenario["kind"] == "synthetic", "UNSUPPORTED encounter kind")
        self.deck, self.scenario = deck, scenario
        relics = deck["additional_relics"]
        if set(relics) - BENCHMARK_RELICS:
            raise NotImplementedError(f"UNSUPPORTED additional relics: {sorted(set(relics) - BENCHMARK_RELICS)}")
        require(len(relics) == len(set(relics)), "Duplicate relic")
        self.relics = frozenset(relics)
        self.cards = card_models
        self.zones = dict(draw=list(draw_order), hand=[], discard=[], exhaust=[], powers=[], playing=[])
        self.check_zones()
        self.reshuffles = iter(reshuffles)
        self.shuffle_provider = shuffle_provider
        self.used_shuffles = []
        horizon = scenario["horizon"]
        require(type(horizon) is int and 1 <= horizon <= 10, "Invalid horizon")
        order = scenario["enemy_order"]
        require(1 <= len(order) <= 3 and Counter(order) == Counter(scenario["enemies"].keys()),
                "Invalid enemy order")
        self.e = {key: deepcopy(scenario["enemies"][key]) for key in order}
        for enemy in self.e.values():
            require(set(enemy) == {"hp", "block", "strength", "weak", "vulnerable", "intents"},
                    "UNSUPPORTED enemy state")
            require(all(type(enemy[key]) is int and enemy[key] >= 0
                        for key in ("hp", "block", "strength", "weak", "vulnerable")) and enemy["hp"] > 0,
                    "Invalid initial enemy state")
            require(len(enemy["intents"]) == horizon, "Intent schedule does not match horizon")
            for intent in enemy["intents"]:
                require(set(intent) == {"block", "hits"}, "UNSUPPORTED enemy intent")
                require(isinstance(intent["hits"], list) and
                        all(type(value) is int and value >= 0 for value in [intent["block"], *intent["hits"]]),
                        "Invalid enemy intent")
        require(set(scenario["player"]) == {"hp", "max_hp", "block", "powers"}
                and scenario["player"]["block"] == 0 and scenario["player"]["powers"] == {},
                "UNSUPPORTED initial player state")
        self.hp = scenario["player"]["hp"]
        self.max_hp = scenario["player"]["max_hp"]
        require(type(self.hp) is int and type(self.max_hp) is int and 0 < self.hp <= self.max_hp, "Invalid player HP")
        self.block = 0
        self.energy = 0
        self.p = Counter()
        self.turn = 0
        self.status = "ongoing"
        self.rows = []
        self.events = []
        self.reset_metrics()

    def reset_metrics(self):
        self.metrics = dict(damage=0, block_gained=0, effective_block=0, hp_lost=0,
                            self_hp_lost=0, hp_recovered=0, energy_spent=0,
                            setup_energy=0, setup_cards=0)
        self.generated = Counter()
        self.consumed = Counter()
        self.lost_this_turn = False
        self.events = []

    def snapshot(self):
        return deepcopy(dict(zones=self.zones, hp=self.hp, energy=self.energy, block=self.block,
                             powers=dict(self.p), lost_hp_this_turn=self.lost_this_turn, enemies=self.e))

    def event(self, event_type, **details):
        self.check_zones()
        self.events.append(dict(type=event_type, **details, after=self.snapshot()))

    def check_zones(self):
        actual = Counter(card for zone in self.zones.values() for card in zone)
        require(actual == Counter(self.cards.keys()), "Card instance conservation failed")
        require(len(self.zones["hand"]) <= 10, "Hand cap exceeded")

    def gain_power(self, key, amount):
        self.p[key] += amount
        self.generated[key] += amount
        self.event("power_gain", power=key, amount=amount)

    def gain_block(self, amount, source):
        self.block += amount
        self.metrics["block_gained"] += amount
        self.generated["block"] += amount
        self.event("block_gain", amount=amount, source=source)

    def gain_energy(self, amount, source):
        self.energy += amount
        self.generated["energy"] += amount
        self.event("energy_gain", amount=amount, source=source)

    def draw(self, count):
        for _ in range(count):
            if len(self.zones["hand"]) == 10:
                self.event("hand_full")
                break
            if not self.zones["draw"]:
                discard = self.zones["discard"]
                if not discard:
                    break
                order = (self.shuffle_provider(discard) if self.shuffle_provider
                         else next(self.reshuffles, None))
                require(order is not None and Counter(order) == Counter(discard),
                        "Reshuffle must contain exactly the current discard")
                self.used_shuffles.append(list(order))
                self.zones["draw"].extend(order)
                discard.clear()
                self.event("reshuffle", order=list(order))
            card = self.zones["draw"].pop(0)
            self.zones["hand"].append(card)
            self.generated["card_draws"] += 1
            self.event("draw", card=card)
            self.after_draw(card)
            if not any(enemy["hp"] for enemy in self.e.values()):
                break

    def start(self):
        require(self.status == "ongoing", "Turn after termination")
        require(self.turn == len(self.rows), "Previous turn still open")
        require(self.turn < self.scenario["horizon"], "Turn after horizon")
        self.turn += 1
        self.reset_metrics()
        self.before = self.snapshot()
        self.before_start()
        if not self.keep_block():
            self.consumed["block"] += self.block
            self.block = 0
        self.energy = 0
        self.gain_energy(self.deck["base_energy"], "turn_refresh")
        self.after_energy_reset()
        if "ECTOPLASM" in self.relics:
            self.gain_energy(1, "ECTOPLASM")
        if self.turn == 1:
            if "ANCHOR" in self.relics:
                self.gain_block(10, "ANCHOR")
            if "VAJRA" in self.relics:
                self.gain_power("strength", 1)
            if "LANTERN" in self.relics:
                self.gain_energy(1, "LANTERN")
        self.drawing_opening_hand = True
        self.draw(self.hand_size() + (2 if self.turn == 1 and "BAG_OF_PREPARATION" in self.relics else 0))
        self.drawing_opening_hand = False
        self.after_start()
        self.opening_hand = list(self.zones["hand"])

    @staticmethod
    def modified_damage(base, strength, weak, vulnerable):
        numerator = max(0, base + strength)
        return numerator * (3 if weak else 4) * (3 if vulnerable else 2) // 8

    def attack(self, target, base, source, *, powered=True, unblockable=False, strength=None):
        enemy = self.e[target]
        if strength is None:
            strength = self.p["strength"]
        damage = self.modified_damage(base, strength, self.p["weak"], enemy["vulnerable"]) if powered else base
        blocked = 0 if unblockable else min(enemy["block"], damage)
        enemy["block"] -= blocked
        lost = min(enemy["hp"], damage - blocked)
        enemy["hp"] -= lost
        self.metrics["damage"] += lost
        self.event("hit", source=source, target=target, base=base, modified=damage,
                   blocked=blocked, hp_lost=lost, overkill=damage - blocked - lost)
        return lost

    def lose_hp(self, amount, source, *, own_turn, hit=None):
        lost = min(self.hp, amount)
        self.hp -= lost
        self.metrics["hp_lost"] += lost
        self.consumed["hp"] += lost
        if own_turn:
            self.metrics["self_hp_lost"] += lost
            self.lost_this_turn |= bool(lost)
            self.event("self_hp_loss", source=source, amount=lost, requested=amount)
        else:
            self.event("enemy_hit", source=source, hp_lost=lost, **hit)

    def exhaust(self, card):
        self.zones["hand"].remove(card)
        self.zones["exhaust"].append(card)
        self.consumed["cards_exhausted"] += 1
        self.event("exhaust", card=card)
        self.after_exhaust(card)

    def keep_block(self):
        return False

    def after_exhaust(self, card):
        pass

    def before_start(self):
        pass

    def after_energy_reset(self):
        pass

    def hand_size(self):
        return 5

    def after_start(self):
        pass

    def after_draw(self, card):
        pass

    def before_discard(self):
        pass

    def keep_in_hand(self, card):
        return False

    def before_enemy_side(self):
        pass

    def after_player_flush(self):
        pass

    def after_enemy_side(self):
        pass

    def block_at_enemy(self, original):
        return original

    def end(self):
        require(self.turn == len(self.rows) + 1, "No active turn")
        available_block = self.block
        if self.status == "ongoing":
            self.before_discard()
            if self.status == "ongoing":
                remaining = [key for key in self.zones["hand"] if not self.keep_in_hand(key)]
                self.zones["discard"].extend(remaining)
                self.zones["hand"] = [key for key in self.zones["hand"] if key not in remaining]
                self.event("discard_hand")
                self.after_player_flush()
            if self.status == "ongoing":
                self.before_enemy_side()
            for key, enemy in self.e.items():
                if self.status != "ongoing" or not enemy["hp"] or not self.hp:
                    continue
                intent = enemy["intents"][self.turn - 1]
                # Synthetic enemies stipulate their Block behavior explicitly.
                enemy["block"] = intent["block"]
                self.event("enemy_intent", enemy=key, intent=intent)
                for raw in intent["hits"]:
                    damage = self.modified_damage(raw, enemy["strength"], enemy["weak"], self.p["vulnerable"])
                    blocked = min(self.block, damage)
                    self.block -= blocked
                    self.consumed["block"] += blocked
                    self.metrics["effective_block"] += blocked
                    self.lose_hp(damage - blocked, key, own_turn=False,
                                 hit=dict(base=raw, modified=damage, blocked=blocked))
                    if not self.hp:
                        self.status = "defeat"
                        break
            if self.status == "ongoing":
                self.after_enemy_side()
            for key, enemy in self.e.items():
                if self.status != "ongoing" or not enemy["hp"] or not self.hp:
                    continue
                for power in ("weak", "vulnerable"):
                    if enemy[power]:
                        enemy[power] -= 1
                        self.consumed[f"enemy_{power}"] += 1
                        self.event("enemy_debuff_decay", target=key, power=power)
        self.metrics["net_hp_lost"] = self.metrics["hp_lost"] - self.metrics["hp_recovered"]
        self.metrics["energy_wasted"] = self.energy
        energy_sink = "energy_expired" if self.status == "ongoing" else "energy_unused_at_end"
        self.consumed[energy_sink] += self.energy
        previous_damage = self.rows[-1]["cumulative_damage"] if self.rows else 0
        self.rows.append(dict(turn=self.turn, **self.metrics,
                              cumulative_damage=previous_damage + self.metrics["damage"],
                              block_before_enemy=self.block_at_enemy(available_block), opening_hand=self.opening_hand,
                              generated=dict(self.generated), consumed=dict(self.consumed),
                              before=self.before, after=self.snapshot(), events=self.events))

    def result(self):
        require(self.status != "ongoing" or self.turn == self.scenario["horizon"], "Incomplete replay")
        require(self.turn == len(self.rows), "Open turn")
        require(next(self.reshuffles, None) is None, "Unused reshuffle order")
        cumulative = self.rows[-1]["cumulative_damage"]
        milestones = {}
        for turn in (1, 3, 5, 10):
            milestones[f"T{turn}"] = (self.rows[turn - 1]["cumulative_damage"]
                                       if turn <= len(self.rows) else "UNKNOWN")
        milestone_reasons = {key: ("horizon" if int(key[1:]) > self.scenario["horizon"] else self.status)
                             for key, value in milestones.items() if value == "UNKNOWN"}
        totals = {key: sum(row[key] for row in self.rows) for key in self.metrics}
        resources = {}
        for name in ("generated", "consumed"):
            total = Counter()
            for row in self.rows:
                total.update(row[name])
            resources[name] = dict(total)
        return dict(evidence="CALCULATED", termination=self.status if self.status != "ongoing" else "horizon",
                    turns_observed=len(self.rows), total_damage=cumulative, damage_milestones=milestones,
                    milestone_reasons=milestone_reasons,
                    peak_turn_damage=max(row["damage"] for row in self.rows),
                    peak_hit_damage=max((event["hp_lost"] for row in self.rows for event in row["events"]
                                         if event["type"] == "hit"), default=0),
                    kill_turn=self.turn if self.status == "victory" else None,
                    totals=totals, resources=resources, turns=self.rows)


