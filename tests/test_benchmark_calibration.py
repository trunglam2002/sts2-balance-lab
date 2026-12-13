"""Targeted regression tests for Phase 7 projections, relics and metrics."""

from collections import Counter
from pathlib import Path
from random import Random
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from benchmark_metrics import normalize
from benchmark_policy import search
from combat_replay import instances
from defect_mechanics import Defect
from ironclad_library import make_scenarios
from ironclad_replay import METADATA, Replay
from necrobinder_mechanics import Necrobinder
from regent_mechanics import Regent
from silent_mechanics import Silent
from vanilla_calibration import compile_seeded, stats


class CalibrationTest(TestCase):
    def start(self, engine, tokens, *, hp=50, hits=(), relics=(), horizon=1):
        counts = Counter((key.rstrip("+"), int(key.endswith("+"))) for key in tokens.split())
        deck = dict(METADATA, id="test", tier="C" if relics else "A",
                    character=getattr(engine, "character", "ironclad"), archetype="test", core_cards=[],
                    starting_relic=getattr(engine, "relic", "BURNING_BLOOD"), additional_relics=list(relics),
                    base_energy=3, cards=[dict(id=key, count=count, upgrade=level)
                                          for (key, level), count in counts.items()])
        scenario = next(make_scenarios())
        scenario.update(horizon=horizon, hp_profile="normalized")
        scenario["enemies"]["A"].update(hp=hp, intents=[dict(block=0, hits=list(hits))] * horizon)
        cards = list(instances(deck, engine.catalog))
        options = {} if engine is Replay else {"choose": lambda kind, candidates, _: candidates[0]}
        replay = engine(deck, scenario, cards, [], **options)
        replay.start()
        return replay

    def decision(self, replay):
        return search(replay)["card"].split(":")[0]

    def test_lethal_precedes_block(self):
        r = self.start(Replay, "DEFEND_IRONCLAD STRIKE_IRONCLAD", hp=6, hits=[30])
        self.assertEqual(self.decision(r), "STRIKE_IRONCLAD")

    def test_strength_and_vulnerable_before_attacks(self):
        r = self.start(Replay, "TWIN_STRIKE INFLAME")
        self.assertEqual(self.decision(r), "INFLAME")
        r = self.start(Replay, "TWIN_STRIKE TAUNT")
        self.assertEqual(self.decision(r), "TAUNT")

    def test_avoid_self_loss_when_no_payoff(self):
        r = self.start(Replay, "BLOODLETTING")
        self.assertIsNone(search(r))

    def test_power_setup_is_discounted_at_short_horizon(self):
        short = self.start(Replay, "DEMON_FORM+ STRIKE_IRONCLAD", horizon=1)
        long = self.start(Replay, "DEMON_FORM+ STRIKE_IRONCLAD", horizon=5)
        self.assertEqual(self.decision(short), "STRIKE_IRONCLAD")
        self.assertEqual(self.decision(long), "DEMON_FORM")

    def test_exhaust_preserves_attack_payoff(self):
        r = self.start(Replay, "BURNING_PACT ASHEN_STRIKE+ DEFEND_IRONCLAD")
        action = search(r)
        self.assertTrue(action["card"].startswith("BURNING_PACT:"))
        self.assertTrue(action["exhaust"].startswith("DEFEND_IRONCLAD:"))

    def test_generate_stars_before_comet(self):
        r = self.start(Regent, "SOLAR_STRIKE+ COMET", hp=40)
        r.state["stars"] = 3
        self.assertEqual(self.decision(r), "SOLAR_STRIKE")

    def test_forge_before_blade(self):
        r = self.start(Regent, "WROUGHT_IN_WAR+ SOVEREIGN_BLADE", hp=35)
        r.state["forge"] = 7
        self.assertEqual(self.decision(r), "WROUGHT_IN_WAR")

    def test_focus_before_dualcast(self):
        r = self.start(Defect, "DEFRAGMENT+ DUALCAST", hp=19)
        self.assertEqual(self.decision(r), "DEFRAGMENT")
        self.assertEqual(r.orbs, ["lightning"])

    def test_projection_replans_after_draw_without_inspecting_order(self):
        r = self.start(Silent, "PREPARED STRIKE_SILENT DEFEND_SILENT MEMENTO_MORI SURVIVOR "
                              "DEADLY_POISON TACTICIAN REFLEX STRIKE_SILENT")
        # Silent sees seven cards. The two remaining cards are hidden.
        self.assertEqual(len(r.zones["draw"]), 2)
        original = r.snapshot()
        first = search(r)
        self.assertIsNotNone(first)
        self.assertEqual(r.snapshot(), original)
        r.zones["draw"].reverse()
        self.assertEqual(search(r), first)
        self.assertEqual(r.used_decisions, [])
        self.assertEqual(r.used_shuffles, [])

    def test_relics_resolve_in_opening_and_refresh(self):
        r = self.start(Replay, "STRIKE_IRONCLAD " * 14, hits=[12], horizon=2,
                       relics=["ANCHOR", "VAJRA", "LANTERN", "ECTOPLASM", "BAG_OF_PREPARATION"])
        self.assertEqual((r.energy, r.block, r.p["strength"], len(r.opening_hand)), (5, 10, 1, 7))
        r.play(dict(card=r.opening_hand[0], target="A"))
        r.end()
        self.assertEqual((r.rows[0]["damage"], r.rows[0]["effective_block"]), (7, 10))
        r.start()
        self.assertEqual((r.energy, r.block, r.p["strength"], len(r.opening_hand)), (4, 0, 1, 5))

    def test_normalized_mitigation_absorption_and_doom(self):
        r = self.start(Necrobinder, "SCOURGE+ AFTERLIFE+", hp=16, hits=[12])
        r.e["A"]["weak"] = 1
        while action := search(r):
            r.play(action)
        r.end()
        row = normalize(r.result())
        self.assertEqual(row["kill_turn"], 1)
        self.assertEqual(row["totals"]["doom_executed_hp"], 16)
        self.assertEqual(row["totals"]["actual_hp_damage"], 0)
        self.assertEqual(row["totals"]["damage_mitigation_outside_block"], 3)
        self.assertEqual(row["totals"]["summon_damage_absorption"], 9)

    def test_summon_before_osty_attack_when_osty_is_dead(self):
        r = self.start(Necrobinder, "FETCH AFTERLIFE+", hp=3)
        r.state["osty_hp"] = 0
        self.assertEqual(self.decision(r), "AFTERLIFE")

    def test_overkill_and_percentile_missing_data(self):
        r = self.start(Replay, "HEMOKINESIS+", hp=7)
        r.play(dict(card=r.zones["hand"][0], target="A"))
        r.end()
        totals = normalize(r.result())["totals"]
        self.assertEqual((totals["raw_damage"], totals["actual_hp_damage"], totals["overkill"]), (20, 7, 13))
        self.assertEqual((totals["self_hp_loss"], totals["hp_recovery"], totals["net_hp_lost"]), (2, 2, 0))
        self.assertEqual(stats([None, "UNKNOWN", 7]), dict(n=1, median=7, p10=None, p90=None))
        result = stats(range(10))
        self.assertEqual((result["p10"], result["p90"]), (0.9, 8.1))

    def test_paired_seed_starts_with_same_unbiased_shuffle(self):
        r = self.start(Silent, "POISONED_STAB+ NOXIOUS_FUMES+ " + "STRIKE_SILENT " * 12)
        r.deck["core_cards"] = ["POISONED_STAB", "NOXIOUS_FUMES"]
        expected = list(instances(r.deck, Silent.catalog))
        Random(7100).shuffle(expected)
        for policy in ("legacy", "search"):
            trace, _ = compile_seeded(Silent, r.deck, r.scenario, 7100, policy)
            self.assertEqual(trace["draw_pile"], expected)
