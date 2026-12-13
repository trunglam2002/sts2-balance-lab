"""Shared Phase 6 action contract and character hook interface."""

from dataclasses import dataclass
from itertools import count

from combat_replay import CombatReplay, instances, require
from ironclad_replay import METADATA


@dataclass(frozen=True)
class Card:
    id: str
    type: str
    cost: int
    effects: tuple
    target: str = "none"
    stars: int = 0
    keywords: tuple = ()
    setup: bool = False


def card(catalog, id, type, cost, *effects, target="none", stars=0, keywords=(), setup=False, level=0):
    catalog[id, level] = Card(id, type, cost, effects, target, stars, keywords, setup)


class VanillaReplay(CombatReplay):
    def __init__(self, deck, scenario, draw_order, reshuffles, *, decisions=(), choose=None,
                 shuffle_provider=None):
        if deck["tier"] not in ("A", "B", "C") or (deck["starting_relic"], deck["base_energy"]) != (self.relic, 3):
            raise NotImplementedError("UNSUPPORTED tier, starting relic or base Energy")
        require(deck["character"] == self.character, "Character mismatch")
        self.state = {}
        self.next_instance = count(1)
        self.decisions = iter(decisions)
        self.choose = choose
        self.used_decisions = []
        self.delayed = {}
        self.played = []
        super().__init__(deck, scenario, draw_order, reshuffles, card_models=instances(deck, self.catalog),
                         shuffle_provider=shuffle_provider)

    def reset_metrics(self):
        super().reset_metrics()
        self.metrics["executed_hp"] = 0

    def snapshot(self):
        return super().snapshot() | {"character_state": self.state.copy() | self.entity_snapshot(),
                                     "delayed": self.delayed.copy()}

    def entity_snapshot(self):
        return {}

    def decision(self, kind, candidates):
        candidates = list(candidates)
        require(bool(candidates), f"No candidates for {kind}")
        if self.choose is None:
            entry = next(self.decisions, None)
            require(isinstance(entry, dict) and entry.get("kind") == kind and
                    "value" in entry, f"Missing or out-of-order {kind} decision")
            value = entry["value"]
        else:
            value = self.choose(kind, candidates, self)
        require(value in candidates and any(type(value) is type(item) and value == item for item in candidates),
                f"Invalid {kind} decision")
        self.used_decisions.append(dict(kind=kind, value=value))
        return value

    def living(self):
        return [key for key, enemy in self.e.items() if enemy["hp"]]

    def finish_if_lethal(self):
        if not self.living() and self.status == "ongoing":
            self.status = "victory"
            self.event("victory")

    def move(self, key, source, destination):
        if destination == "hand" and len(self.zones["hand"]) == 10:
            destination = "discard"
        self.zones[source].remove(key)
        self.zones[destination].append(key)
        self.event("move", card=key, source=source, destination=destination)

    def create(self, id, destination="hand", level=0):
        if not self.living():
            return
        key = f"{id}:{level}:created-{next(self.next_instance)}"
        if destination == "hand" and len(self.zones["hand"]) == 10:
            destination = "discard"
        pile = self.zones[destination]
        position = self.decision("draw_insert", range(len(pile) + 1)) if destination == "draw" else len(pile)
        self.cards[key] = self.catalog[id, level]
        pile.insert(position, key)
        self.generated[f"created_{id}"] += 1
        self.event("create", card=key, destination=destination, position=position)
        self.after_create(id)

    def after_create(self, id):
        pass

    def before_start(self):
        self.played.clear()
        if self.turn == 1:
            self.combat_start()

    def combat_start(self):
        pass

    def hand_size(self):
        return 5 + self.delayed.get("draw", 0)

    def after_energy_reset(self):
        energy = self.delayed.pop("energy", 0)
        if energy:
            self.gain_energy(energy, "delayed")

    def after_start(self):
        self.delayed.pop("draw", None)
        self.start_mechanics()
        self.finish_if_lethal()

    def start_mechanics(self):
        pass

    def before_discard(self):
        if not self.living():
            self.finish_if_lethal()
            return
        self.end_mechanics()
        self.finish_if_lethal()
        if self.status == "ongoing":
            for key in list(self.zones["hand"]):
                if "ethereal" in self.cards[key].keywords:
                    self.exhaust(key)

    def end_mechanics(self):
        pass

    def keep_in_hand(self, key):
        return "retain" in self.cards[key].keywords

    def after_player_flush(self):
        self.pre_enemy_block = self.block

    def block_at_enemy(self, original):
        return self.pre_enemy_block

    def end(self):
        self.pre_enemy_block = self.block
        super().end()
        row = self.rows[-1]
        require(row["generated"].get("energy", 0) == row["energy_spent"] + row["energy_wasted"],
                "Energy budget violation")

    def destination(self, model):
        if model.type == "Power":
            return "powers"
        return "exhaust" if "exhaust" in model.keywords else "discard"

    def playable(self, key):
        model = self.cards[key]
        return model.cost <= self.energy and model.stars <= self.state.get("stars", 0)

    def play(self, action, *, auto=False):
        require(self.status == "ongoing" and self.turn == len(self.rows) + 1, "Card play outside active turn")
        require(set(action) <= {"card", "target"}, "Unknown action field")
        key = action["card"]
        source = next((zone for zone in ("discard", "draw", "hand") if key in self.zones[zone]),
                      "discard") if auto else "hand"
        require(key in self.zones[source], f"Card outside {source}: {key}")
        model = self.cards[key]
        require(auto or self.playable(key), f"Insufficient Energy or Stars: {key}")
        target = action.get("target")
        require(target in self.living() if model.target == "single" else target is None, "Invalid target")
        energy = 0 if auto else model.cost
        self.energy -= energy
        self.metrics["energy_spent"] += energy
        self.consumed["energy"] += energy
        if model.stars:
            self.state["stars"] -= model.stars
            self.consumed["stars"] += model.stars
        if model.type == "Power" or model.setup:
            self.metrics["setup_energy"] += energy
            self.metrics["setup_cards"] += 1
        self.zones[source].remove(key)
        self.zones["playing"].append(key)
        self.event("play", action=action, cost=energy, stars=model.stars, auto=auto)
        context = self.before_card(model)
        for effect, *args in model.effects:
            if self.living():
                self.effect(effect, key, target, *args)
        self.played.append(key)
        if self.living():
            self.after_card(key, context)
        destination = self.destination(model)
        if destination == "exhaust":
            self.consumed["cards_exhausted"] += 1
        self.move(key, "playing", destination)
        if not self.zones["playing"]:
            self.finish_if_lethal()

    def before_card(self, model):
        return None

    def after_card(self, key, context):
        pass

    def effect(self, effect, key, target, *args):
        model = self.cards[key]
        source = model.id
        if effect == "hit":
            damage, *hits = args
            for _ in range(hits[0] if hits else 1):
                for enemy in self.living() if model.target == "all" else [target]:
                    if self.e[enemy]["hp"]:
                        self.attack(enemy, damage, source)
        elif effect == "block":
            self.gain_block(args[0], source)
        elif effect == "energy":
            self.gain_energy(args[0], source)
        elif effect == "draw":
            self.draw(args[0])
        elif effect == "power":
            self.gain_power(*args)
        elif effect == "delay":
            resource, amount = args
            self.delayed[resource] = self.delayed.get(resource, 0) + amount
            self.generated[f"delayed_{resource}"] += amount
            self.event("delay", resource=resource, amount=amount)
        elif effect in ("weak", "vulnerable"):
            self.debuff(effect, args[0], self.living() if model.target == "all" else [target])
        else:
            self.character_effect(effect, key, target, *args)

    def debuff(self, name, amount, targets):
        for target in targets:
            if self.e[target]["hp"]:
                self.e[target][name] = self.e[target].get(name, 0) + amount
                self.generated[f"enemy_{name}"] += amount
                self.event("debuff", power=name, target=target, amount=amount)

    def character_effect(self, effect, key, target, *args):
        raise NotImplementedError(f"UNSUPPORTED effect: {effect}")

    def result(self):
        require(next(self.decisions, None) is None, "Unused replay decision")
        return super().result()


def verify(engine, deck, scenario, trace):
    for obj in deck, scenario, trace:
        require(all(obj.get(key) == value for key, value in METADATA.items()), "Unsupported version or scope")
    require((trace["deck"], trace["scenario"], trace["character"], trace["tier"])
            == (deck["id"], scenario["id"], deck["character"], deck["tier"]), "Replay identity mismatch")
    replay = engine(deck, scenario, trace["draw_pile"], trace["reshuffles"], decisions=trace["decisions"])
    for actions in trace["turns"]:
        replay.start()
        for action in actions:
            replay.play(action)
        replay.end()
    return replay.result()
