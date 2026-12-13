"""Silent cards and hooks from the pinned build."""

from functools import partial

from vanilla_replay import VanillaReplay, card

CARDS = {}
add = partial(card, CARDS)
add("STRIKE_SILENT", "Attack", 1, ("hit", 6), target="single")
add("DEFEND_SILENT", "Skill", 1, ("block", 5))
add("NEUTRALIZE", "Attack", 0, ("hit", 3), ("weak", 1), target="single")
add("NEUTRALIZE", "Attack", 0, ("hit", 4), ("weak", 2), target="single", level=1)
add("SURVIVOR", "Skill", 1, ("block", 8), ("discard", 1))
add("DEADLY_POISON", "Skill", 1, ("poison", 5), target="single")
add("DEADLY_POISON", "Skill", 1, ("poison", 7), target="single", level=1)
add("POISONED_STAB", "Attack", 1, ("hit", 6), ("poison", 3), target="single")
add("POISONED_STAB", "Attack", 1, ("hit", 8), ("poison", 4), target="single", level=1)
add("HAZE", "Skill", 2, ("poison", 4), ("weak", 1), target="all")
add("NOXIOUS_FUMES", "Power", 1, ("power", "fumes", 2))
add("NOXIOUS_FUMES", "Power", 1, ("power", "fumes", 3), level=1)
add("ACCURACY", "Power", 1, ("power", "accuracy", 4))
add("ACCURACY", "Power", 1, ("power", "accuracy", 6), level=1)
add("BLADE_DANCE", "Skill", 1, ("shiv", 3), keywords=("exhaust",))
add("BLADE_DANCE", "Skill", 1, ("shiv", 4), keywords=("exhaust",), level=1)
add("CLOAK_AND_DAGGER", "Skill", 1, ("block", 6), ("shiv", 1))
add("SHIV", "Attack", 0, ("shiv_hit", 4), target="single", keywords=("exhaust",))
add("BACKFLIP", "Skill", 1, ("block", 5), ("draw", 2))
add("BACKFLIP", "Skill", 1, ("block", 8), ("draw", 2), level=1)
add("SPEEDSTER", "Power", 2, ("power", "speedster", 2))
add("ADRENALINE", "Skill", 0, ("energy", 1), ("draw", 2), keywords=("exhaust",))
add("PREDATOR", "Attack", 2, ("hit", 15), ("delay", "draw", 2), target="single")
add("DAGGER_SPRAY", "Attack", 1, ("hit", 4, 2), target="all")
add("ACROBATICS", "Skill", 1, ("draw", 3), ("discard", 1))
add("PREPARED", "Skill", 0, ("draw", 1), ("discard", 1))
add("PREPARED", "Skill", 0, ("draw", 2), ("discard", 2), level=1)
add("REFLEX", "Skill", 3, ("draw", 2), keywords=("sly",))
add("TACTICIAN", "Skill", 3, ("energy", 1), keywords=("sly",))
add("TACTICIAN", "Skill", 3, ("energy", 2), keywords=("sly",), level=1)
add("MEMENTO_MORI", "Attack", 1, ("mori", 9, 4), target="single")


class Silent(VanillaReplay):
    character = "silent"
    relic = "RING_OF_THE_SNAKE"
    catalog = CARDS

    def before_start(self):
        self.state["discarded"] = 0
        super().before_start()

    def hand_size(self):
        return super().hand_size() + (2 if self.turn == 1 else 0)

    def start_mechanics(self):
        if self.p["fumes"]:
            self.debuff("poison", self.p["fumes"], self.living())

    def after_draw(self, card):
        if self.p["speedster"] and not self.drawing_opening_hand:
            for target in self.living():
                self.attack(target, self.p["speedster"], "SPEEDSTER", powered=False)

    def before_enemy_side(self):
        for key in self.living():
            self.poison_tick(key)
        self.finish_if_lethal()

    def poison_tick(self, key):
        enemy = self.e[key]
        if enemy.get("poison"):
            self.attack(key, enemy["poison"], "POISON", powered=False, unblockable=True)
            if enemy["hp"]:
                enemy["poison"] -= 1
                self.consumed["enemy_poison"] += 1
                self.event("poison_decay", target=key)

    def character_effect(self, effect, key, target, *args):
        if effect == "poison":
            targets = self.living() if self.cards[key].target == "all" else [target]
            self.debuff("poison", args[0], targets)
        elif effect == "shiv":
            for _ in range(args[0]):
                self.create("SHIV")
        elif effect == "shiv_hit":
            self.attack(target, args[0] + self.p["accuracy"], "SHIV")
        elif effect == "mori":
            self.attack(target, args[0] + args[1] * self.state["discarded"], "MEMENTO_MORI")
        elif effect == "discard":
            chosen = []
            candidates = self.zones["hand"].copy()
            for _ in range(min(args[0], len(candidates))):
                selected = self.decision("discard", candidates)
                candidates.remove(selected)
                chosen.append(selected)
            for selected in chosen:
                self.state["discarded"] += 1
                self.consumed["cards_discarded"] += 1
                self.move(selected, "hand", "discard")
            for selected in chosen:
                if "sly" in self.cards[selected].keywords and self.living():
                    self.play(dict(card=selected), auto=True)
        else:
            super().character_effect(effect, key, target, *args)
    def policy_score(self, key, effects, needed):
        if "discard" in effects:
            if any("sly" in self.cards[item].keywords for item in self.zones["hand"]):
                return 27
            return -10 if "block" not in effects else 0
        if "poison" in effects:
            return 8 if self.scenario["horizon"] > 3 else 0
        if "mori" in effects:
            return 3 * self.state["discarded"]
        if "shiv" in effects:
            return self.p["accuracy"] * 2
        return 0
