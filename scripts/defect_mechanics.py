"""Defect orb queue, Focus, Energy and card recursion."""

from functools import partial

from vanilla_replay import VanillaReplay, card

CARDS = {}
add = partial(card, CARDS)
add("STRIKE_DEFECT", "Attack", 1, ("hit", 6), target="single")
add("DEFEND_DEFECT", "Skill", 1, ("block", 5))
add("ZAP", "Skill", 1, ("channel", "lightning", 1))
add("DUALCAST", "Skill", 1, ("dualcast",))
add("BALL_LIGHTNING", "Attack", 1, ("hit", 7), ("channel", "lightning", 1), target="single")
add("BALL_LIGHTNING", "Attack", 1, ("hit", 10), ("channel", "lightning", 1), target="single", level=1)
add("DEFRAGMENT", "Power", 1, ("power", "focus", 1))
add("DEFRAGMENT", "Power", 1, ("power", "focus", 2), level=1)
add("CAPACITOR", "Power", 1, ("slots", 2))
add("COLD_SNAP", "Attack", 1, ("hit", 6), ("channel", "frost", 1), target="single")
add("COLD_SNAP", "Attack", 1, ("hit", 9), ("channel", "frost", 1), target="single", level=1)
add("COOLHEADED", "Skill", 1, ("channel", "frost", 1), ("draw", 1))
add("COOLHEADED", "Skill", 1, ("channel", "frost", 1), ("draw", 2), level=1)
add("GLACIER", "Skill", 2, ("block", 6), ("channel", "frost", 2))
add("GLACIER", "Skill", 2, ("block", 9), ("channel", "frost", 2), level=1)
add("BEAM_CELL", "Attack", 0, ("hit", 3), ("vulnerable", 1), target="single")
add("HOLOGRAM", "Skill", 1, ("block", 3), ("recall",), keywords=("exhaust",))
add("HOLOGRAM", "Skill", 1, ("block", 5), ("recall",), level=1)
add("CLAW", "Attack", 0, ("claw", 3, 2), target="single")
add("CLAW", "Attack", 0, ("claw", 4, 3), target="single", level=1)
add("ALL_FOR_ONE", "Attack", 2, ("hit", 10), ("recall_zero",), target="single")
add("ALL_FOR_ONE", "Attack", 2, ("hit", 14), ("recall_zero",), target="single", level=1)
add("FUSION", "Skill", 1, ("channel", "plasma", 1), keywords=("exhaust",))
add("FUSION", "Skill", 1, ("channel", "plasma", 1), level=1)
add("CHARGE_BATTERY", "Skill", 1, ("block", 7), ("delay", "energy", 1))
add("CHARGE_BATTERY", "Skill", 1, ("block", 10), ("delay", "energy", 1), level=1)
add("SUBROUTINE", "Power", 1, ("power", "subroutine", 1))
add("SUBROUTINE", "Power", 0, ("power", "subroutine", 1), level=1)
add("SUPERCRITICAL", "Skill", 0, ("energy", 4), keywords=("exhaust",))
add("SUPERCRITICAL", "Skill", 0, ("energy", 6), keywords=("exhaust",), level=1)
add("SWEEPING_BEAM", "Attack", 1, ("hit", 6), ("draw", 1), target="all")


class Defect(VanillaReplay):
    character = "defect"
    relic = "CRACKED_CORE"
    catalog = CARDS

    def combat_start(self):
        self.state.update(slots=3, claw_bonus=0)
        self.orbs = []
        self.channel("lightning")

    def entity_snapshot(self):
        return {"orbs": list(getattr(self, "orbs", []))}

    def channel(self, orb):
        if len(self.orbs) == self.state["slots"]:
            self.evoke()
        if self.living():
            self.orbs.append(orb)
            self.generated[f"orb_{orb}"] += 1
            self.event("channel", orb=orb)

    def evoke(self, *, dequeue=True):
        if self.orbs and self.living():
            orb = self.orbs[0]
            if dequeue:
                self.orbs.pop(0)
                self.consumed[f"orb_{orb}"] += 1
            self.event("evoke", orb=orb, dequeue=dequeue)
            self.trigger(orb, evoke=True)

    def trigger(self, orb, *, evoke=False):
        if not self.living():
            return
        source = f"{orb}_{'evoke' if evoke else 'passive'}"
        self.event("orb_trigger", orb=orb, evoke=evoke)
        if orb == "plasma":
            self.gain_energy(2 if evoke else 1, source)
        elif orb == "frost":
            self.gain_block(max(0, (5 if evoke else 2) + self.p["focus"]), source)
        elif orb == "lightning":
            target = self.decision("lightning_target", self.living())
            self.attack(target, max(0, (8 if evoke else 3) + self.p["focus"]), source, powered=False)

    def start_mechanics(self):
        for orb in self.orbs:
            if orb == "plasma":
                self.trigger(orb)

    def end_mechanics(self):
        for orb in self.orbs:
            if orb != "plasma":
                self.trigger(orb)

    def before_card(self, model):
        return self.p["subroutine"] if model.type == "Power" else 0

    def after_card(self, key, context):
        if context:
            self.gain_energy(context, "SUBROUTINE")

    def character_effect(self, effect, key, target, *args):
        if effect == "channel":
            orb, amount = args
            for _ in range(amount):
                self.channel(orb)
        elif effect == "dualcast":
            self.evoke(dequeue=False)
            self.evoke()
        elif effect == "slots":
            self.state["slots"] += args[0]
            self.generated["orb_slots"] += args[0]
            self.event("orb_slots", amount=args[0])
        elif effect == "claw":
            self.attack(target, args[0] + self.state["claw_bonus"], "CLAW")
            self.state["claw_bonus"] += args[1]
            self.event("claw_scaling", amount=args[1])
        elif effect == "recall":
            candidates = self.zones["discard"]
            if candidates:
                self.move(self.decision("recursion", candidates), "discard", "hand")
        elif effect == "recall_zero":
            for selected in list(self.zones["discard"]):
                if self.cards[selected].cost == 0:
                    self.move(selected, "discard", "hand")
        else:
            super().character_effect(effect, key, target, *args)

    def policy_score(self, key, effects, needed):
        if "dualcast" in effects:
            if not self.orbs:
                return -100
            if self.orbs[0] == "frost":
                return min(needed, 10 + 2 * self.p["focus"]) * 3 - 8
            return 18 if self.orbs[0] == "lightning" else 25
        if "channel" in effects:
            orb, amount = effects["channel"]
            return {"lightning": 6, "frost": min(needed, 4 * amount) * 2, "plasma": 13}[orb]
        if "recall_zero" in effects:
            return 12 * sum(self.cards[item].cost == 0 for item in self.zones["discard"]) - 5
        if "recall" in effects and self.zones["discard"]:
            return 8
        if effects.get("power") == ("subroutine", 1):
            return 12
        if "claw" in effects:
            return 10 + self.state["claw_bonus"]
        return 0
