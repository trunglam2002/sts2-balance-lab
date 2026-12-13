"""Focused tests for the supported Phase 6 mechanics and persisted matrix."""

from collections import Counter
from importlib import import_module
from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from combat_replay import instances
from defect_mechanics import Defect
from ironclad_library import make_scenarios
from ironclad_replay import LIBRARY, METADATA, read, verify as verify_ironclad
from necrobinder_mechanics import Necrobinder
from regent_mechanics import Regent
from silent_mechanics import Silent
from vanilla_library import CHARACTERS, OUTPUT, VARIATIONS
from vanilla_replay import verify


class MechanicsTest(TestCase):
    def engine(self, model, cards, *, hits=(), hp=100, block=0, horizon=1, **options):
        counts = Counter((id.rstrip("+"), int(id.endswith("+"))) for id in cards.split())
        deck = dict(METADATA, id="test", character=model.character, tier="A", starting_relic=model.relic,
                    base_energy=3, additional_relics=[], archetype="test",
                    cards=[dict(id=id, count=n, upgrade=level) for (id, level), n in counts.items()])
        scenario = next(make_scenarios())
        scenario["horizon"] = horizon
        scenario["enemies"]["A"].update(hp=hp, block=block, intents=[dict(block=0, hits=list(hits))] * horizon)
        return model(deck, scenario, list(instances(deck, model.catalog)), [], **options)

    def play(self, replay, card, target=None):
        action = dict(card=next(key for key in replay.zones["hand"] if key.startswith(card + ":")))
        if target:
            action["target"] = target
        replay.play(action)

    def test_silent_poison_ticks_after_flush_before_hit_and_bypasses_block(self):
        r = self.engine(Silent, "DEADLY_POISON POISONED_STAB", hp=15, block=10, hits=[12])
        r.start()
        self.play(r, "DEADLY_POISON", "A")
        self.play(r, "POISONED_STAB", "A")
        r.end()
        hit = next(i for i, event in enumerate(r.events) if event.get("source") == "POISON")
        intent = next(i for i, event in enumerate(r.events) if event["type"] == "enemy_intent")
        self.assertLess(hit, intent)
        self.assertEqual((r.events[hit]["blocked"], r.e["A"]["hp"], r.e["A"]["poison"]), (0, 7, 7))

    def test_silent_shivs_have_distinct_ids_accuracy_and_exhaust(self):
        r = self.engine(Silent, "ACCURACY BLADE_DANCE")
        r.start()
        self.play(r, "ACCURACY")
        self.play(r, "BLADE_DANCE")
        shivs = r.zones["hand"].copy()
        self.assertEqual(len(set(shivs)), 3)
        for _ in shivs:
            self.play(r, "SHIV", "A")
        r.end()
        self.assertTrue(set(shivs) <= set(r.zones["exhaust"]))
        self.assertEqual(r.result()["total_damage"], 24)

    def test_silent_prepared_discards_batch_before_sly_and_mori(self):
        r = self.engine(Silent, "PREPARED+ REFLEX TACTICIAN MEMENTO_MORI STRIKE_SILENT", choose=lambda k, c, r: c[0],
                        shuffle_provider=lambda discard: discard.copy())
        r.start()
        self.play(r, "PREPARED")
        self.assertEqual((r.state["discarded"], r.energy), (2, 4))
        auto = [i for i, e in enumerate(r.events) if e["type"] == "play" and e["auto"]]
        discarded = [i for i, e in enumerate(r.events) if e.get("source") == "hand"]
        self.assertLess(max(discarded), min(auto))
        self.play(r, "MEMENTO_MORI", "A")
        self.assertEqual(r.metrics["damage"], 17)
        r.end()

    def test_silent_opening_draw_excludes_speedster_but_backflip_triggers_it(self):
        r = self.engine(Silent, "SPEEDSTER BACKFLIP " + "STRIKE_SILENT " * 10,
                        horizon=2, shuffle_provider=lambda discard: discard.copy())
        r.start()
        self.assertEqual(len(r.opening_hand), 7)
        self.play(r, "SPEEDSTER")
        self.play(r, "BACKFLIP")
        self.assertEqual(r.metrics["damage"], 4)
        r.end()
        r.start()
        self.assertEqual(r.metrics["damage"], 0)
        r.end()

    def test_defect_dualcast_oldest_and_focus_frost_passive(self):
        r = self.engine(Defect, "DEFRAGMENT+ COLD_SNAP DUALCAST", hits=[7],
                        choose=lambda k, c, r: c[0])
        r.start()
        self.play(r, "DEFRAGMENT")
        self.play(r, "COLD_SNAP", "A")
        self.play(r, "DUALCAST")
        self.assertEqual(r.orbs, ["frost"])
        r.end()
        result = r.result()
        self.assertEqual(result["total_damage"], 26)
        self.assertEqual((result["totals"]["effective_block"], result["totals"]["hp_lost"]), (4, 3))
        self.assertEqual([e["dequeue"] for e in r.events if e["type"] == "evoke"], [False, True])

    def test_defect_overflow_evoke_then_channel_and_plasma_after_refresh(self):
        r = self.engine(Defect, "FUSION CAPACITOR GLACIER", horizon=2, choose=lambda k, c, r: c[0])
        r.start()
        self.play(r, "FUSION")
        self.play(r, "GLACIER")
        self.assertEqual(r.orbs, ["plasma", "frost", "frost"])
        self.assertEqual(r.metrics["damage"], 8)
        r.end()
        r.shuffle_provider = lambda discard: discard.copy()
        r.start()
        self.assertEqual(r.energy, 4)
        self.play(r, "CAPACITOR")
        self.assertEqual(r.state["slots"], 5)
        r.end()

    def test_defect_recursion_uses_existing_instance_and_subroutine_skips_self(self):
        r = self.engine(Defect, "SUBROUTINE+ BEAM_CELL HOLOGRAM DEFRAGMENT ALL_FOR_ONE",
                        choose=lambda k, c, r: c[0])
        r.start()
        self.play(r, "SUBROUTINE")
        self.assertEqual(r.energy, 3)
        self.play(r, "DEFRAGMENT")
        self.assertEqual(r.energy, 3)
        self.play(r, "BEAM_CELL", "A")
        self.play(r, "HOLOGRAM")
        self.assertIn("BEAM_CELL:0:1", r.zones["hand"])
        self.play(r, "BEAM_CELL", "A")
        self.play(r, "ALL_FOR_ONE", "A")
        self.assertEqual(r.zones["hand"], ["BEAM_CELL:0:1"])
        r.end()

    def test_regent_stars_are_spent_before_attack_and_cannot_go_negative(self):
        r = self.engine(Regent, "FALLING_STAR COMET VENERATE")
        r.start()
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            self.play(r, "COMET", "A")
        self.play(r, "FALLING_STAR", "A")
        self.play(r, "VENERATE")
        self.assertEqual(r.state["stars"], 3)
        self.assertEqual(r.events[3]["type"], "draw")
        play = next(event for event in r.events if event["type"] == "play")
        self.assertEqual(play["after"]["character_state"]["stars"], 1)
        r.end()

    def test_regent_forge_single_retained_blade_and_creation_triggers(self):
        r = self.engine(Regent, "ARSENAL REFINE_BLADE+ WROUGHT_IN_WAR", horizon=2,
                        shuffle_provider=lambda discard: discard.copy())
        r.start()
        self.play(r, "ARSENAL")
        self.play(r, "REFINE_BLADE")
        self.play(r, "WROUGHT_IN_WAR", "A")
        self.assertEqual((r.state["forge"], r.state["created"], r.p["strength"]), (19, 1, 1))
        r.end()
        self.assertEqual(r.zones["hand"], ["SOVEREIGN_BLADE:0:created-1"])
        r.start()
        self.assertEqual(r.energy, 4)
        self.play(r, "SOVEREIGN_BLADE", "A")
        r.end()
        self.assertEqual(r.rows[-1]["damage"], 30)

    def test_regent_creation_overflow_and_late_skill_hook(self):
        r = self.engine(Regent, "GATHER_LIGHT VENERATE DEFEND_REGENT LUNAR_BLAST PROPHESIZE MAKE_IT_SO")
        r.start()
        self.play(r, "GATHER_LIGHT")
        self.play(r, "VENERATE")
        self.play(r, "DEFEND_REGENT")
        self.assertIn("MAKE_IT_SO:0:1", r.zones["hand"])
        self.play(r, "LUNAR_BLAST", "A")
        self.assertEqual(r.metrics["damage"], 12)
        r.end()
        r = self.engine(Regent, "PILLAR_OF_CREATION COLLISION_COURSE PROPHESIZE " + "STRIKE_REGENT " * 12)
        r.start()
        self.play(r, "PILLAR_OF_CREATION")
        self.play(r, "PROPHESIZE")
        r.create("DEBRIS")
        r.create("DEBRIS")
        self.assertEqual(len(r.zones["hand"]), 10)
        self.assertEqual(sum(key.startswith("DEBRIS:") for key in r.zones["discard"]), 1)
        self.assertEqual((r.state["created"], r.block), (2, 4))

    def test_necrobinder_sacrifice_revive_and_osty_overflow(self):
        r = self.engine(Necrobinder, "BODYGUARD SACRIFICE+ FETCH", horizon=2, hits=[20],
                        shuffle_provider=lambda discard: discard.copy())
        r.start()
        self.play(r, "BODYGUARD")
        self.play(r, "SACRIFICE")
        self.assertEqual((r.block, r.state["osty_hp"]), (18, 0))
        self.play(r, "FETCH", "A")
        self.assertEqual(r.metrics["damage"], 0)
        r.end()
        self.assertEqual(r.rows[0]["hp_lost"], 2)
        r.start()
        self.assertEqual((r.state["osty_hp"], r.state["osty_max_hp"]), (1, 1))
        r.end()
        self.assertEqual(r.rows[1]["hp_lost"], 19)

    def test_necrobinder_doom_executes_after_enemy_hit(self):
        r = self.engine(Necrobinder, "SHROUD SCOURGE", hp=13, hits=[8])
        r.start()
        self.play(r, "SHROUD")
        self.play(r, "SCOURGE", "A")
        self.assertEqual(r.e["A"]["hp"], 13)
        r.end()
        self.assertEqual(r.result()["kill_turn"], 1)
        self.assertEqual((r.metrics["hp_lost"], r.metrics["executed_hp"], r.metrics["damage"]), (4, 13, 0))
        events = [e["type"] for e in r.events]
        self.assertLess(events.index("enemy_hit"), events.index("doom_execute"))

    def test_necrobinder_upgraded_soul_and_devour_life(self):
        r = self.engine(Necrobinder, "DEVOUR_LIFE REAVE+ SOUL_STORM PARSE DEFILE STRIKE_NECROBINDER",
                        choose=lambda k, c, r: c[0], shuffle_provider=lambda discard: discard.copy())
        r.start()
        self.play(r, "DEVOUR_LIFE")
        self.play(r, "REAVE", "A")
        self.assertIn("SOUL:1:created-1", r.zones["draw"])
        r.draw(1)
        self.play(r, "SOUL")
        self.assertEqual(r.state["osty_hp"], 2)
        self.assertIn("SOUL:1:created-1", r.zones["exhaust"])
        self.play(r, "SOUL_STORM", "A")
        self.assertEqual(r.metrics["damage"], 26)
        r.end()

    def test_necrobinder_ethereal_play_and_expire_are_distinct(self):
        r = self.engine(Necrobinder, "SPIRIT_OF_ASH DEFILE PARSE PULL_FROM_BELOW")
        r.start()
        self.play(r, "SPIRIT_OF_ASH")
        self.play(r, "DEFILE", "A")
        self.play(r, "PULL_FROM_BELOW", "A")
        r.end()
        self.assertIn("PARSE:0:1", r.zones["exhaust"])
        self.assertIn("DEFILE:0:1", r.zones["discard"])
        self.assertEqual((r.state["ethereal_played"], r.block, r.metrics["damage"]), (1, 4, 18))

    def test_silent_predator_and_fumes_start_hooks(self):
        r = self.engine(Silent, "NOXIOUS_FUMES PREDATOR " + "STRIKE_SILENT " * 15, horizon=2)
        r.start()
        self.play(r, "NOXIOUS_FUMES")
        self.play(r, "PREDATOR", "A")
        r.end()
        self.assertEqual(r.e["A"].get("poison", 0), 0)
        r.start()
        self.assertEqual((len(r.opening_hand), r.e["A"]["poison"]), (7, 2))
        r.end()
        self.assertEqual(r.metrics["damage"], 2)

    def test_defect_claw_scales_all_copies_before_recursion(self):
        r = self.engine(Defect, "CLAW CLAW HOLOGRAM", choose=lambda kind, candidates, replay: candidates[0])
        r.start()
        self.play(r, "CLAW", "A")
        self.play(r, "CLAW", "A")
        self.play(r, "HOLOGRAM")
        self.play(r, "CLAW", "A")
        self.assertEqual(r.metrics["damage"], 15)
        r.end()

    def test_regent_furnace_generates_only_one_blade_across_turns(self):
        r = self.engine(Regent, "FURNACE REFINE_BLADE", horizon=2,
                        shuffle_provider=lambda discard: discard.copy())
        r.start()
        self.play(r, "FURNACE")
        r.end()
        r.start()
        self.assertEqual((r.state["forge"], r.state["created"]), (5, 1))
        self.play(r, "REFINE_BLADE")
        self.assertEqual((r.state["forge"], r.state["created"]), (13, 1))
        r.end()

    def test_necrobinder_spur_heals_existing_osty_after_summon(self):
        r = self.engine(Necrobinder, "BODYGUARD SPUR", horizon=2, hits=[4],
                        shuffle_provider=lambda discard: discard.copy())
        r.start()
        self.play(r, "BODYGUARD")
        r.end()
        self.assertEqual((r.state["osty_hp"], r.state["osty_max_hp"]), (2, 6))
        r.start()
        self.play(r, "SPUR")
        self.assertEqual((r.state["osty_hp"], r.state["osty_max_hp"]), (10, 10))
        r.end()

    def test_necrobinder_defeat_stops_intents_and_doom(self):
        r = self.engine(Necrobinder, "SCOURGE", hp=13, hits=[100, 100])
        r.start()
        self.play(r, "SCOURGE", "A")
        r.end()
        self.assertEqual((r.status, r.e["A"]["hp"], r.metrics["executed_hp"]), ("defeat", 13, 0))
        self.assertEqual(sum(e["type"] == "enemy_hit" for e in r.events), 1)
        with self.assertRaisesRegex(ValueError, "Turn after termination"):
            r.start()

    def test_invalid_random_choice_target_and_unsupported_tier(self):
        r = self.engine(Defect, "DUALCAST", decisions=[dict(kind="lightning_target", value="Z")])
        r.start()
        with self.assertRaisesRegex(ValueError, "Invalid target"):
            r.play(dict(card="DUALCAST:0:1", target="A"))
        with self.assertRaisesRegex(ValueError, "Invalid lightning_target"):
            self.play(r, "DUALCAST")
        with self.assertRaisesRegex(NotImplementedError, "UNSUPPORTED tier"):
            Defect(r.deck | {"tier": "D"}, r.scenario, [], [])


class PublishedTest(TestCase):
    def test_phase6_matrix_replays_from_disk(self):
        for character in CHARACTERS:
            engine = getattr(import_module(f"{character}_mechanics"), character.title())
            report = read(OUTPUT / f"{character}-benchmark.json")
            self.assertEqual(len(report["decks"]), 12)
            decks = {deck["id"]: deck for deck in report["decks"]}
            scenarios = {item["id"]: item for item in report["scenarios"]}
            self.assertEqual(len(report["replays"]), 180)
            self.assertEqual({(r["deck"], r["scenario"], r["draw"]) for r in report["replays"]},
                             {(deck, scenario, draw) for deck in decks for scenario in scenarios
                              for draw in VARIATIONS})
            for row in report["replays"]:
                with self.subTest(replay=row["id"]):
                    deck = decks[row["deck"]]
                    self.assertEqual(deck, read(OUTPUT / character / "decks" / f"{deck['id']}.json"))
                    actual = read(OUTPUT / row["result"])
                    computed = verify(engine, deck, scenarios[row["scenario"]], read(OUTPUT / row["input"]))
                    self.assertEqual(computed, {key: actual[key] for key in computed})

    def test_phase5_published_snapshots_match(self):
        report = read(LIBRARY / "ironclad-benchmark.json")
        decks = {row["id"]: row for row in report["decks"]}
        scenarios = {row["id"]: row for row in report["scenarios"]}
        self.assertEqual(len(report["replays"]), 182)
        for row in report["replays"]:
            with self.subTest(replay=row["id"]):
                actual = read(LIBRARY / row["result"])
                computed = verify_ironclad(decks[row["deck"]], scenarios[row["scenario"]],
                                           read(LIBRARY / row["input"]))
                self.assertEqual(computed, {key: actual[key] for key in computed})
