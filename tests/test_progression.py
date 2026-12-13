import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from balance_progression import compare, progression


def case():
    play = {"card": "A", "label": "Strike", "destination": "discard", "status": "VERIFIED",
            "evidence": ["fixture"], "spend": {"energy": 1}, "metrics": {"damage": 6}}
    return {"name": "Test", "comparison_budget": {"game_version": "v0.111.1",
            "scope": "vanilla_solo", "stage": "early", "roll": "normal", "enemy_profile": "two hits",
            "base_energy": 3, "upgrades": 0, "rares": 0, "relics": 1, "prior_setup_energy": 0,
            "prior_setup_turns": 0}, "deck": ["A"], "draw_pile": ["A"], "reshuffles": [["A"]],
            "player_hp": 40, "enemy_hp": 30, "initial": {"block": 3, "bone": 2},
            "mitigation_resource": "bone", "horizon": 3,
            "turns": [{"draw": 1, "actions": [play], "enemy_hits": [4, 4]} for _ in range(2)]}


class ProgressionTest(unittest.TestCase):
    def test_continuity_and_per_hit_hp_loss(self):
        result = progression(case())
        first, second, missing = result["turns"]
        self.assertEqual((first["hp_loss"], second["hp_loss"], second["cumulative_damage"]), (2, 4, 12))
        self.assertEqual(second["zones"]["discard"], ["A"])
        self.assertEqual(missing["status"], "UNKNOWN")

    def test_missing_shuffle_and_invalid_zone(self):
        incomplete = case()
        incomplete["reshuffles"] = []
        self.assertIn("reshuffle", progression(incomplete)["turns"][1]["reason"])
        invalid = case()
        invalid["reshuffles"] = [["A", "A"]]
        with self.assertRaisesRegex(ValueError, "permutation"):
            progression(invalid)
        unavailable = case()
        unavailable["turns"][0]["actions"][0]["destination"] = "exhaust"
        with self.assertRaisesRegex(ValueError, "current hand"):
            progression(unavailable)

    def test_comparison_budget_and_setup(self):
        left = case()
        right = deepcopy(left)
        right["comparison_budget"]["rares"] = 1
        self.assertEqual(compare(progression(left), progression(right))["budget_mismatches"], ["rares"])
        right["comparison_budget"]["rares"] = 0
        right["turns"][0]["actions"][0]["setup"] = True
        self.assertEqual(compare(progression(left), progression(right))["status"], "SETUP_UNMATCHED")

    def test_lethal_skips_end_and_enemy_steps(self):
        lethal = case()
        lethal["enemy_hp"] = 5
        lethal["turns"] = lethal["turns"][:1]
        lethal["turns"][0]["end_steps"] = [{"label": "Unsupported", "status": "UNKNOWN"}]
        result = progression(lethal)
        self.assertEqual(result["turns"][0]["damage"], 5)
        self.assertEqual(result["turns"][0]["enemy_events"], [])
        self.assertEqual(result["turns"][1]["reason"], "Combat ended.")
