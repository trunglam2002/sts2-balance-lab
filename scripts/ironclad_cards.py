"""Card parameters transcribed from the pinned Ironclad card rows and local build."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Card:
    id: str
    type: str
    cost: int = 1
    damage: int = 0
    hits: int = 1
    block: int = 0
    draw: int = 0
    vulnerable: int = 0
    weak: int = 0
    hp: int = 0
    energy: int = 0
    strength: int = 0
    exhaust_bonus: int = 0
    power: str = ""
    amount: int = 0
    all_enemies: bool = False


CARDS = {}
ALIASES = {}


def register(alias, card_id, type, upgrade, **base):
    ALIASES[alias] = card_id
    CARDS[card_id, 0] = Card(card_id, type, **base)
    CARDS[card_id, 1] = Card(card_id, type, **(base | upgrade))


register("s", "STRIKE_IRONCLAD", "Attack", {"damage": 9}, damage=6)
register("d", "DEFEND_IRONCLAD", "Skill", {"block": 8}, block=5)
register("b", "BASH", "Attack", {"damage": 10, "vulnerable": 3}, cost=2, damage=8, vulnerable=2)
register("t", "TWIN_STRIKE", "Attack", {"damage": 7}, damage=5, hits=2)
register("i", "INFLAME", "Power", {"amount": 3}, power="strength", amount=2)
register("u", "UPPERCUT", "Attack", {"weak": 2, "vulnerable": 2}, cost=2,
         damage=13, weak=1, vulnerable=1)
register("m", "DEMON_FORM", "Power", {"amount": 4}, cost=3, power="demon_form", amount=3)
register("w", "IRON_WAVE", "Attack", {"damage": 7, "block": 7}, damage=5, block=5)
register("r", "SHRUG_IT_OFF", "Skill", {"block": 11}, block=8, draw=1)
register("p", "POMMEL_STRIKE", "Attack", {"damage": 10, "draw": 2}, damage=9, draw=1)
register("f", "FEEL_NO_PAIN", "Power", {"amount": 4}, power="feel_no_pain", amount=3)
register("x", "SECOND_WIND", "Skill", {"block": 7}, block=5)
register("a", "ASHEN_STRIKE", "Attack", {"exhaust_bonus": 4}, damage=6, exhaust_bonus=3)
register("k", "BURNING_PACT", "Skill", {"draw": 3}, draw=2)
register("l", "BLOODLETTING", "Skill", {"energy": 3}, cost=0, hp=3, energy=2)
register("v", "RUPTURE", "Power", {"amount": 2}, power="rupture", amount=1)
register("h", "HEMOKINESIS", "Attack", {"damage": 20}, hp=2, damage=15)
register("z", "SPITE", "Attack", {"hits": 3}, cost=0, damage=5, hits=2)
register("y", "BLOOD_WALL", "Skill", {"block": 20}, cost=2, hp=2, block=16)
register("c", "BARRICADE", "Power", {"cost": 2}, cost=3, power="barricade", amount=1)
register("j", "BODY_SLAM", "Attack", {"cost": 0})
register("n", "TAUNT", "Skill", {"block": 7, "vulnerable": 2}, block=6, vulnerable=1)
register("o", "THUNDERCLAP", "Attack", {"damage": 7}, damage=4, vulnerable=1, all_enemies=True)
register("e", "BREAKTHROUGH", "Attack", {"damage": 13}, damage=9, hp=1, all_enemies=True)

