"""Necrobinder Osty, Doom, Souls and Ethereal hooks."""

from functools import partial

from vanilla_replay import VanillaReplay, card

CARDS = {}
add = partial(card, CARDS)
add("STRIKE_NECROBINDER", "Attack", 1, ("hit", 6), target="single")
add("DEFEND_NECROBINDER", "Skill", 1, ("block", 5))
add("BODYGUARD", "Skill", 1, ("summon", 5))
add("UNLEASH", "Attack", 1, ("osty_hit", 6), target="single")
add("UNLEASH", "Attack", 1, ("osty_hit", 9), target="single", level=1)
add("FETCH", "Attack", 0, ("fetch", 3), target="single")
add("AFTERLIFE", "Skill", 1, ("summon", 6), keywords=("exhaust",))
add("AFTERLIFE", "Skill", 1, ("summon", 9), keywords=("exhaust",), level=1)
add("SPUR", "Skill", 1, ("summon", 3), ("osty_heal", 5), keywords=("retain",))
add("SACRIFICE", "Skill", 1, ("sacrifice",), keywords=("retain",))
add("SACRIFICE", "Skill", 0, ("sacrifice",), keywords=("retain",), level=1)
add("NEGATIVE_PULSE", "Skill", 1, ("block", 5), ("doom", 7), target="all")
add("NEGATIVE_PULSE", "Skill", 1, ("block", 6), ("doom", 11), target="all", level=1)
add("SCOURGE", "Skill", 1, ("doom", 13), ("draw", 1), target="single")
add("SCOURGE", "Skill", 1, ("doom", 16), ("draw", 2), target="single", level=1)
add("DEATHBRINGER", "Skill", 2, ("doom", 21), ("weak", 1), target="all")
add("SHROUD", "Power", 1, ("power", "shroud", 3))
add("REAVE", "Attack", 1, ("hit", 10), ("soul", 1, 0), target="single")
add("REAVE", "Attack", 1, ("hit", 13), ("soul", 1, 1), target="single", level=1)
add("GRAVE_WARDEN", "Skill", 1, ("block", 8), ("soul", 1, 0))
add("GRAVE_WARDEN", "Skill", 1, ("block", 11), ("soul", 1, 0), level=1)
add("CAPTURE_SPIRIT", "Skill", 1, ("unblocked", 3), ("soul", 3, 0), target="single")
add("DEVOUR_LIFE", "Power", 1, ("power", "devour_life", 1))
add("SOUL", "Skill", 0, ("draw", 2), keywords=("exhaust",))
add("SOUL", "Skill", 0, ("draw", 3), keywords=("exhaust",), level=1)
add("SOUL_STORM", "Attack", 1, ("soul_storm", 9, 4), target="single")
add("SOUL_STORM", "Attack", 1, ("soul_storm", 9, 6), target="single", level=1)
add("DEFILE", "Attack", 1, ("hit", 13), target="single", keywords=("ethereal",))
add("DEFILE", "Attack", 1, ("hit", 17), target="single", keywords=("ethereal",), level=1)
add("SPIRIT_OF_ASH", "Power", 1, ("power", "spirit_of_ash", 4))
add("PULL_FROM_BELOW", "Attack", 1, ("ethereal_hits", 5), target="single")
add("PULL_FROM_BELOW", "Attack", 1, ("ethereal_hits", 7), target="single", level=1)
add("PARSE", "Skill", 1, ("draw", 3), keywords=("ethereal",))
add("WISP", "Skill", 0, ("energy", 1), keywords=("exhaust",))


class Necrobinder(VanillaReplay):
    character = "necrobinder"
    relic = "BOUND_PHYLACTERY"
    catalog = CARDS

    def combat_start(self):
        self.state.update(osty_hp=0, osty_max_hp=0, ethereal_played=0)
        self.summon(1)

    def after_energy_reset(self):
        super().after_energy_reset()
        if self.turn > 1:
            self.summon(1)

    def summon(self, amount):
        hp = self.state["osty_hp"]
        self.state["osty_max_hp"] = (self.state["osty_max_hp"] if hp else 0) + amount
        self.state["osty_hp"] = hp + amount
        self.generated["summon"] += amount
        self.event("summon", amount=amount, revived=not hp)

    def lose_hp(self, amount, source, *, own_turn, hit=None):
        if not own_turn and self.state["osty_hp"] and amount:
            absorbed = min(amount, self.state["osty_hp"])
            self.state["osty_hp"] -= absorbed
            self.consumed["osty_hp"] += absorbed
            self.event("osty_intercept", amount=absorbed, enemy=source)
            amount -= absorbed
        super().lose_hp(amount, source, own_turn=own_turn, hit=hit)

    def after_enemy_side(self):
        doomed = [target for target in self.living()
                  if self.e[target].get("doom", 0) >= self.e[target]["hp"]]
        for target in doomed:
            enemy = self.e[target]
            self.metrics["executed_hp"] += enemy["hp"]
            removed = enemy["hp"]
            enemy["hp"] = 0
            self.event("doom_execute", target=target, hp_removed=removed)
        self.finish_if_lethal()

    def after_card(self, key, context):
        model = self.cards[key]
        if model.id == "SOUL" and self.p["devour_life"]:
            self.summon(self.p["devour_life"])
        if "ethereal" in model.keywords:
            self.state["ethereal_played"] += 1
            self.event("ethereal_played", card=key)
            if self.p["spirit_of_ash"]:
                self.gain_block(self.p["spirit_of_ash"], "SPIRIT_OF_ASH")

    def character_effect(self, effect, key, target, *args):
        source = self.cards[key].id
        if effect == "summon":
            self.summon(args[0])
        elif effect == "osty_heal":
            amount = min(args[0], self.state["osty_max_hp"] - self.state["osty_hp"])
            self.state["osty_hp"] += amount
            self.generated["osty_healing"] += amount
            self.event("osty_heal", amount=amount)
        elif effect == "sacrifice":
            if self.state["osty_hp"]:
                self.consumed["osty_hp"] += self.state["osty_hp"]
                self.state["osty_hp"] = 0
                self.event("sacrifice")
                self.gain_block(3 * self.state["osty_max_hp"], source)
        elif effect in ("osty_hit", "fetch"):
            if self.state["osty_hp"]:
                bonus = self.state["osty_hp"] if effect == "osty_hit" else 0
                self.attack(target, args[0] + bonus, source, strength=0)
                if effect == "fetch" and key not in self.played and self.living():
                    self.draw(1)
        elif effect == "doom":
            targets = self.living() if self.cards[key].target == "all" else [target]
            for enemy in targets:
                self.debuff("doom", args[0], [enemy])
                if self.p["shroud"]:
                    self.gain_block(self.p["shroud"], "SHROUD")
        elif effect == "soul":
            for _ in range(args[0]):
                self.create("SOUL", "draw", level=args[1])
        elif effect == "unblocked":
            self.attack(target, args[0], source, powered=False, unblockable=True)
        elif effect == "soul_storm":
            souls = sum(self.cards[item].id == "SOUL" for item in self.zones["exhaust"])
            self.attack(target, args[0] + args[1] * souls, source)
        elif effect == "ethereal_hits":
            for _ in range(self.state["ethereal_played"]):
                if self.e[target]["hp"]:
                    self.attack(target, args[0], source)
        else:
            super().character_effect(effect, key, target, *args)

    def policy_score(self, key, effects, needed):
        hp = self.state["osty_hp"]
        if "sacrifice" in effects:
            excess = max(0, needed - hp)
            return 4 * min(excess, 3 * self.state["osty_max_hp"]) if hp and excess else -100
        if "summon" in effects:
            return 10 + 3 * min(effects["summon"][0], max(0, needed - hp))
        if "osty_hit" in effects or "fetch" in effects:
            return 9 + hp if hp else -100
        if "doom" in effects:
            return 8 + (10 if self.p["shroud"] else 0)
        if "ethereal_hits" in effects:
            return self.state["ethereal_played"] * 5 if self.state["ethereal_played"] else -100
        if "ethereal" in self.cards[key].keywords:
            return 10 + self.p["spirit_of_ash"]
        if "soul_storm" in effects:
            return 7 + 4 * sum(self.cards[item].id == "SOUL" for item in self.zones["exhaust"])
        return 0
