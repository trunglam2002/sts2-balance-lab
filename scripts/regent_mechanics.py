"""Regent Stars, Forge, Skill counts and generated-card effects."""

from functools import partial

from combat_replay import require
from vanilla_replay import VanillaReplay, card

CARDS = {}
add = partial(card, CARDS)
add("STRIKE_REGENT", "Attack", 1, ("hit", 6), target="single")
add("DEFEND_REGENT", "Skill", 1, ("block", 5))
add("FALLING_STAR", "Attack", 0, ("hit", 8), ("weak", 1), ("vulnerable", 1), target="single", stars=2)
add("VENERATE", "Skill", 1, ("stars", 2))
add("GATHER_LIGHT", "Skill", 1, ("block", 8), ("stars", 1))
add("SOLAR_STRIKE", "Attack", 1, ("hit", 9), ("stars", 1), target="single")
add("SOLAR_STRIKE", "Attack", 1, ("hit", 10), ("stars", 2), target="single", level=1)
add("ASTRAL_PULSE", "Attack", 0, ("hit", 6, 2), target="all", stars=3)
add("ASTRAL_PULSE", "Attack", 0, ("hit", 8, 2), target="all", stars=3, level=1)
add("COMET", "Attack", 0, ("hit", 33), ("weak", 3), ("vulnerable", 3), target="single", stars=5)
add("COMET", "Attack", 0, ("hit", 44), ("weak", 3), ("vulnerable", 3), target="single", stars=5, level=1)
add("WROUGHT_IN_WAR", "Attack", 1, ("hit", 7), ("forge", 7), target="single", setup=True)
add("WROUGHT_IN_WAR", "Attack", 1, ("hit", 9), ("forge", 9), target="single", setup=True, level=1)
add("REFINE_BLADE", "Skill", 1, ("forge", 8), ("delay", "energy", 1), setup=True)
add("REFINE_BLADE", "Skill", 1, ("forge", 12), ("delay", "energy", 1), setup=True, level=1)
add("BULWARK", "Skill", 2, ("block", 12), ("forge", 10), setup=True)
add("FURNACE", "Power", 1, ("power", "furnace", 5))
add("FURNACE", "Power", 1, ("power", "furnace", 7), level=1)
add("SOVEREIGN_BLADE", "Attack", 2, ("blade", 10), target="single", keywords=("retain",))
add("LUNAR_BLAST", "Attack", 0, ("lunar", 4), target="single")
add("LUNAR_BLAST", "Attack", 0, ("lunar", 5), target="single", level=1)
add("MAKE_IT_SO", "Attack", 0, ("hit", 6), target="single")
add("MAKE_IT_SO", "Attack", 0, ("hit", 9), target="single", level=1)
add("PROPHESIZE", "Skill", 2, ("draw", 6))
add("COLLISION_COURSE", "Attack", 0, ("hit", 10), ("create", "DEBRIS"), target="single")
add("COLLISION_COURSE", "Attack", 0, ("hit", 14), ("create", "DEBRIS"), target="single", level=1)
add("DEBRIS", "Status", 1, keywords=("exhaust",))
add("ARSENAL", "Power", 1, ("power", "arsenal", 1))
add("PILLAR_OF_CREATION", "Power", 1, ("power", "pillar", 2))
add("PILLAR_OF_CREATION", "Power", 1, ("power", "pillar", 3), level=1)
add("SUPERMASSIVE", "Attack", 1, ("supermassive", 5, 3), target="single")
add("SUPERMASSIVE", "Attack", 1, ("supermassive", 5, 4), target="single", level=1)


class Regent(VanillaReplay):
    character = "regent"
    relic = "DIVINE_RIGHT"
    catalog = CARDS

    def combat_start(self):
        self.state.update(stars=0, forge=0, created=0)
        self.gain_stars(3)

    def gain_stars(self, amount):
        self.state["stars"] += amount
        self.generated["stars"] += amount
        self.event("stars_gain", amount=amount)

    def after_create(self, id):
        self.state["created"] += 1
        if self.p["arsenal"]:
            self.gain_power("strength", self.p["arsenal"])
        if self.p["pillar"]:
            self.gain_block(self.p["pillar"], "PILLAR_OF_CREATION")

    def start_mechanics(self):
        if self.p["furnace"]:
            self.forge(self.p["furnace"])

    def forge(self, amount):
        if not any(model.id == "SOVEREIGN_BLADE" for model in self.cards.values()):
            self.create("SOVEREIGN_BLADE")
        self.state["forge"] += amount
        self.generated["forge"] += amount
        self.event("forge", amount=amount)

    def skill_count(self):
        return sum(self.cards[key].type == "Skill" for key in self.played)

    def after_card(self, key, context):
        if self.cards[key].type == "Skill" and self.skill_count() % 3 == 0:
            for zone in ("draw", "discard", "exhaust"):
                for item in list(self.zones[zone]):
                    if self.cards[item].id == "MAKE_IT_SO":
                        self.move(item, zone, "hand")

    def character_effect(self, effect, key, target, *args):
        if effect == "stars":
            self.gain_stars(args[0])
        elif effect == "forge":
            self.forge(args[0])
        elif effect == "blade":
            self.attack(target, args[0] + self.state["forge"], "SOVEREIGN_BLADE")
        elif effect == "lunar":
            for _ in range(self.skill_count()):
                if self.e[target]["hp"]:
                    self.attack(target, args[0], "LUNAR_BLAST")
        elif effect == "create":
            self.create(args[0])
        elif effect == "supermassive":
            self.attack(target, args[0] + args[1] * self.state["created"], "SUPERMASSIVE")
        else:
            super().character_effect(effect, key, target, *args)

    def end(self):
        super().end()
        row = self.rows[-1]
        require(row["before"]["character_state"].get("stars", 0)
                + row["generated"].get("stars", 0) - row["consumed"].get("stars", 0)
                == self.state["stars"], "Stars budget violation")

    def policy_score(self, key, effects, needed):
        if "forge" in effects:
            return 15 if self.state["forge"] < 20 else 5
        if "blade" in effects:
            return 20 + min(self.state["forge"], 35) if self.state["forge"] >= 12 else -8
        if "lunar" in effects:
            skill_left = any(self.cards[item].type == "Skill" and self.playable(item)
                             and (needed or self.cards[item].id != "DEFEND_REGENT")
                             for item in self.zones["hand"])
            return -100 if skill_left or not self.skill_count() else 10 * self.skill_count()
        if "stars" in effects:
            return 8 if self.state["stars"] < 4 else -8
        if self.cards[key].id == "ASTRAL_PULSE" and len(self.living()) == 1:
            return -14 if any(self.cards[item].id == "COMET" for item in self.zones["hand"]) else -5
        if "supermassive" in effects:
            return min(self.state["created"] * 3, 24)
        if "create" in effects and (self.p["arsenal"] or self.p["pillar"]):
            return 10
        if self.cards[key].type == "Skill" and self.deck["archetype"] == "skill-chain":
            return 12
        return 0
