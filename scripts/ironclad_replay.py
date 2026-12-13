"""Deterministic verifier for authored Ironclad actions in the Phase 5 scenarios."""

from pathlib import Path
import json

from combat_replay import CombatReplay, instances as card_instances, require
from ironclad_cards import CARDS

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "benchmarks/vanilla/ironclad"
METADATA = dict(schema_version=1, game_version="v0.111.1", scope="vanilla_solo", steam_build=26655341)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def instances(deck):
    return card_instances(deck, CARDS)


class Replay(CombatReplay):
    catalog = CARDS

    def __init__(self, deck, scenario, draw_order, reshuffles, *, shuffle_provider=None):
        require(deck["starting_relic"] == "BURNING_BLOOD", "UNSUPPORTED starting relic")
        require(deck["base_energy"] == 3, "UNSUPPORTED base Energy")
        super().__init__(deck, scenario, draw_order, reshuffles,
                         card_models=instances(deck), shuffle_provider=shuffle_provider)

    def keep_block(self):
        return bool(self.p["barricade"])

    def after_start(self):
        if self.p["demon_form"]:
            self.gain_power("strength", self.p["demon_form"])

    def after_exhaust(self, card):
        if self.p["feel_no_pain"]:
            self.gain_block(self.p["feel_no_pain"], "FEEL_NO_PAIN")

    def play(self, action):
        require(self.status == "ongoing" and self.turn == len(self.rows) + 1,
                "Card play outside an active turn")
        require(set(action) <= {"card", "target", "exhaust"}, "Unknown action field")
        key = action["card"]
        require(key in self.zones["hand"], f"Card outside hand: {key}")
        card = self.cards[key]
        require(self.energy >= card.cost, f"Insufficient Energy: {key}")
        target = action.get("target")
        selected = action.get("exhaust")
        needs_target = card.type == "Attack" or card.id == "TAUNT"
        if needs_target and not card.all_enemies:
            require(target in self.e and self.e[target]["hp"] > 0, f"Invalid target: {target}")
        else:
            require(target is None, "Unexpected target")
        if card.id == "BURNING_PACT":
            candidates = [item for item in self.zones["hand"] if item != key]
            require(selected in candidates if candidates else selected is None, "Invalid Exhaust choice")
        else:
            require(selected is None, "Unexpected Exhaust choice")
        self.energy -= card.cost
        self.metrics["energy_spent"] += card.cost
        self.consumed["energy"] += card.cost
        if card.type == "Power":
            self.metrics["setup_energy"] += card.cost
            self.metrics["setup_cards"] += 1
        self.zones["hand"].remove(key)
        self.zones["playing"].append(key)
        self.event("play", action=action, cost=card.cost)

        self.resolve(card, target, selected)
        if card.hp and self.hp and self.p["rupture"]:
            self.gain_power("strength", self.p["rupture"])
        self.zones["playing"].remove(key)
        self.zones["powers" if card.type == "Power" else "discard"].append(key)
        self.event("card_destination", card=key)
        if not self.hp:
            self.status = "defeat"
        elif not any(enemy["hp"] for enemy in self.e.values()):
            self.status = "victory"
            heal = min(6, self.max_hp - self.hp)
            self.hp += heal
            self.metrics["hp_recovered"] += heal
            self.generated["hp"] += heal
            self.event("relic_heal", source="BURNING_BLOOD", amount=heal)

    def resolve(self, card, target, selected):
        if card.hp:
            self.lose_hp(card.hp, card.id, own_turn=True)
            if not self.hp:
                return
        if card.energy:
            self.gain_energy(card.energy, card.id)
        if card.power:
            self.gain_power(card.power, card.amount)
        if card.id == "SECOND_WIND":
            for key in [key for key in self.zones["hand"] if self.cards[key].type != "Attack"]:
                self.exhaust(key)
                self.gain_block(card.block, card.id)
        elif card.block:
            self.gain_block(card.block, card.id)
        if selected is not None:
            self.exhaust(selected)
        if card.type == "Attack":
            base = self.block if card.id == "BODY_SLAM" else card.damage
            base += card.exhaust_bonus * len(self.zones["exhaust"])
            hits = card.hits
            if card.id == "SPITE" and not self.lost_this_turn:
                hits = 1
            for _ in range(hits):
                targets = list(self.e) if card.all_enemies else [target]
                for enemy in targets:
                    if self.e[enemy]["hp"]:
                        self.attack(enemy, base, card.id)
        for enemy in (list(self.e) if card.all_enemies else [target]):
            if enemy is not None and self.e[enemy]["hp"]:
                for power, amount in (("weak", card.weak), ("vulnerable", card.vulnerable)):
                    if amount:
                        self.e[enemy][power] += amount
                        self.generated[f"enemy_{power}"] += amount
                        self.event("debuff", power=power, target=enemy, amount=amount)
        if any(enemy["hp"] for enemy in self.e.values()):
            self.draw(card.draw)

def verify(deck, scenario, trace):
    for obj in (deck, scenario, trace):
        require(all(obj.get(key) == value for key, value in METADATA.items()),
                "UNSUPPORTED schema, game version or scope")
    require(deck["id"] == trace["deck"] and scenario["id"] == trace["scenario"], "Trace ID mismatch")
    engine = Replay(deck, scenario, trace["draw_pile"], trace["reshuffles"])
    for actions in trace["turns"]:
        engine.start()
        for action in actions:
            engine.play(action)
        engine.end()
    return engine.result()
