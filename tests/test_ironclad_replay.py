import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ironclad_library import compile_plan, label, make_decks, make_scenarios, match
from ironclad_replay import LIBRARY, METADATA, Replay, instances, read, verify
from ironclad_cards import ALIASES


class IroncladReplayTests(unittest.TestCase):
    def engine(self, cards, *, hp=80, enemy_hp=150, hits=None, scenario="scaling", shuffles=()):
        deck = dict(METADATA, id="test", cards=[
            dict(id=ALIASES[token[0]], count=count, upgrade=int(token.endswith("+")))
            for token, count in Counter(cards.split()).items()
        ], starting_relic="BURNING_BLOOD", additional_relics=[], base_energy=3)
        profile = next(profile for profile in make_scenarios() if profile["id"] == scenario)
        profile["player"]["hp"] = hp
        profile["enemies"]["A"]["hp"] = enemy_hp
        if hits is not None:
            profile["enemies"]["A"]["intents"][0]["hits"] = hits
        return Replay(deck, profile, list(instances(deck)), shuffles)

    def play(self, engine, spelling, target=None, exhaust=None):
        key = match(engine.zones["hand"], spelling)
        action = {"card": key}
        if target:
            action["target"] = target
        if exhaust:
            action["exhaust"] = match(engine.zones["hand"], exhaust)
        engine.play(action)

    def events(self, engine, event_type):
        return [event for event in engine.events if event["type"] == event_type]

    def test_bash_then_strength_multihit_and_duration(self):
        engine = self.engine("b i t d s")
        engine.start()
        self.play(engine, "b", "A")
        self.play(engine, "i")
        self.assertEqual([hit["modified"] for hit in self.events(engine, "hit")], [8])
        # End-of-turn discard is appended after played Bash. The hand and powers cannot enter this shuffle.
        engine.end()
        self.assertEqual(engine.e["A"]["vulnerable"], 1)
        engine.reshuffles = iter([list(engine.zones["discard"])])
        engine.start()
        self.play(engine, "t", "A")
        self.assertEqual([hit["modified"] for hit in self.events(engine, "hit")], [10, 10])
        self.assertEqual(list(map(label, engine.zones["powers"])), ["i"])
        engine.end()
        self.assertEqual(engine.e["A"]["vulnerable"], 0)

    def test_uppercut_weak_before_each_incoming_hit(self):
        engine = self.engine("u+ d", hits=[7, 7, 7])
        engine.start()
        self.play(engine, "u+", "A")
        self.play(engine, "d")
        engine.end()
        self.assertEqual([hit["modified"] for hit in self.events(engine, "enemy_hit")], [5, 5, 5])
        self.assertEqual([hit["blocked"] for hit in self.events(engine, "enemy_hit")], [5, 0, 0])
        self.assertEqual(engine.rows[0]["hp_lost"], 10)
        self.assertEqual(engine.e["A"]["weak"], 1)
        self.assertEqual(engine.e["A"]["vulnerable"], 1)

    def test_second_wind_matches_phase3_and_keeps_attacks(self):
        engine = self.engine("f x d r k")
        engine.start()
        self.play(engine, "f")
        self.play(engine, "x")
        self.assertEqual(engine.block, 24)
        self.assertEqual([e["amount"] for e in self.events(engine, "block_gain")], [3, 5] * 3)
        self.assertEqual(list(map(label, engine.zones["exhaust"])), ["d", "r", "k"])
        engine = self.engine("f+ x+ a+ d r")
        engine.start()
        self.play(engine, "f+")
        self.play(engine, "x+")
        self.play(engine, "a+", "A")
        self.assertEqual(engine.block, 22)
        self.assertEqual(self.events(engine, "hit")[0]["hp_lost"], 14)

    def test_burning_pact_draw_and_rejects_wrong_choice(self):
        engine = self.engine("k d w t b a s")
        engine.start()
        with self.assertRaisesRegex(ValueError, "Invalid Exhaust"):
            engine.play({"card": match(engine.zones["hand"], "k"), "exhaust": "ASHEN_STRIKE:0:1"})
        self.play(engine, "k", exhaust="d")
        self.assertEqual(list(map(label, engine.zones["exhaust"])), ["d"])
        self.assertEqual(list(map(label, engine.zones["hand"])), ["w", "t", "b", "a", "s"])
        self.assertLess([e["type"] for e in engine.events].index("exhaust"),
                        [e["type"] for e in engine.events].index("card_destination"))

    def test_bloodletting_rupture_spite_matches_research_12(self):
        engine = self.engine("v l z d", hits=[13])
        engine.start()
        for token, target in [("d", None), ("v", None), ("l", None), ("z", "A")]:
            self.play(engine, token, target)
        self.assertEqual((engine.hp, engine.block, engine.energy), (77, 5, 3))
        self.assertEqual([hit["modified"] for hit in self.events(engine, "hit")], [6, 6])
        engine.end()
        self.assertEqual(engine.p["strength"], 1)
        self.assertEqual(engine.rows[0]["self_hp_lost"], 3)
        self.assertEqual(engine.rows[0]["hp_lost"], 11)

    def test_rupture_waits_until_hemokinesis_resolves(self):
        engine = self.engine("v+ h+ z+ l+")
        engine.start()
        self.play(engine, "v+")
        self.play(engine, "h+", "A")
        self.play(engine, "l+")
        self.play(engine, "z+", "A")
        self.assertEqual([hit["modified"] for hit in self.events(engine, "hit")], [20, 9, 9, 9])
        self.assertEqual(engine.energy, 4)
        self.assertEqual(engine.p["strength"], 4)

    def test_demon_form_starts_after_next_draw(self):
        engine = self.engine("m+ s d")
        engine.start()
        self.play(engine, "m+")
        self.assertEqual(engine.p["strength"], 0)
        engine.end()
        engine.reshuffles = iter([list(engine.zones["discard"])])
        engine.start()
        self.assertEqual(engine.p["strength"], 4)
        self.assertEqual(engine.events[-1]["type"], "power_gain")

    def test_barricade_retains_surplus_for_body_slam(self):
        engine = self.engine("c+ d j+ y+ s", hits=[2])
        engine.start()
        self.play(engine, "c+")
        self.play(engine, "d")
        engine.end()
        engine.reshuffles = iter([list(engine.zones["discard"])])
        engine.start()
        self.play(engine, "y+")
        self.play(engine, "j+", "A")
        self.assertEqual(engine.block, 23)
        self.assertEqual(engine.hp, 78)
        self.assertEqual(self.events(engine, "hit")[0]["hp_lost"], 23)

    def test_block_expires_without_barricade_and_draw_checks_reshuffle(self):
        engine = self.engine("d")
        engine.start()
        self.play(engine, "d")
        with self.assertRaisesRegex(ValueError, "outside hand"):
            engine.play({"card": "DEFEND_IRONCLAD:0:1"})
        engine.end()
        engine.reshuffles = iter([["DEFEND_IRONCLAD:1:1"]])
        with self.assertRaisesRegex(ValueError, "permutation|exactly"):
            engine.start()
        self.assertEqual(engine.block, 0)

    def test_hand_cap_leaves_cards_in_draw_order(self):
        engine = self.engine(" ".join(["s"] * 12))
        engine.start()
        engine.draw(20)
        self.assertEqual(len(engine.zones["hand"]), 10)
        self.assertEqual(engine.zones["draw"], ["STRIKE_IRONCLAD:0:11", "STRIKE_IRONCLAD:0:12"])

    def test_draw_cards_resolve_before_discarding_the_card_being_played(self):
        engine = self.engine("p+ r+ d w s b")
        engine.start()
        self.play(engine, "d")
        engine.reshuffles = iter([list(engine.zones["discard"])])
        self.play(engine, "p+", "A")
        self.assertEqual(list(map(label, engine.zones["hand"])), ["r+", "w", "s", "b", "d"])
        engine.reshuffles = iter([list(engine.zones["discard"])])
        self.play(engine, "r+")
        self.assertEqual(engine.block, 16)
        self.assertEqual(list(map(label, engine.zones["hand"]))[-1], "p+")
        self.assertEqual(list(map(label, engine.zones["discard"])), ["r+"])

    def test_aoe_block_vulnerability_and_defeated_target(self):
        engine = self.engine("o+ e+ d w n+", scenario="three-target", enemy_hp=10)
        engine.start()
        self.play(engine, "o+")
        self.play(engine, "e+")
        self.assertEqual([(hit["target"], hit["hp_lost"]) for hit in self.events(engine, "hit")],
                         [("A", 5), ("B", 7), ("C", 4), ("A", 5), ("B", 19), ("C", 19)])
        with self.assertRaisesRegex(ValueError, "Invalid target"):
            self.play(engine, "w", "A")
        self.play(engine, "n+", "B")
        engine.end()
        self.assertEqual(engine.e["B"]["vulnerable"], 2)
        self.assertNotIn("A", [event["source"] for event in self.events(engine, "enemy_hit")])

    def test_block_before_iron_wave_damage(self):
        engine = self.engine("w")
        engine.start()
        self.play(engine, "w", "A")
        self.assertEqual([e["type"] for e in engine.events[-3:]], ["block_gain", "hit", "card_destination"])

    def test_kill_stops_overkill_hits_and_caps_burning_blood(self):
        engine = self.engine("t s d", hp=77, enemy_hp=4, hits=[99])
        engine.start()
        self.play(engine, "t", "A")
        self.assertEqual(len(self.events(engine, "hit")), 1)
        with self.assertRaisesRegex(ValueError, "outside an active turn"):
            self.play(engine, "s", "A")
        engine.end()
        with self.assertRaisesRegex(ValueError, "termination"):
            engine.start()
        result = engine.result()
        self.assertEqual((result["kill_turn"], result["total_damage"], engine.hp), (1, 4, 80))
        self.assertEqual(result["totals"]["hp_recovered"], 3)
        self.assertEqual(result["damage_milestones"]["T3"], "UNKNOWN")
        self.assertEqual(self.events(engine, "enemy_hit"), [])

    def test_enemy_and_self_defeat_stop_without_healing(self):
        engine = self.engine("d", hp=4, hits=[9, 9])
        engine.start()
        engine.end()
        self.assertEqual((engine.status, engine.hp, len(self.events(engine, "enemy_hit"))), ("defeat", 0, 1))
        engine = self.engine("l s", hp=3)
        engine.start()
        self.play(engine, "l")
        engine.end()
        self.assertEqual((engine.status, engine.hp, engine.energy), ("defeat", 0, 3))
        self.assertEqual(engine.result()["totals"]["hp_recovered"], 0)

    def test_unaffordable_and_duplicate_or_wrong_version_inputs(self):
        engine = self.engine("b u d")
        engine.start()
        self.play(engine, "b", "A")
        with self.assertRaisesRegex(ValueError, "Insufficient Energy"):
            self.play(engine, "u", "A")
        deck = next(make_decks())
        scenario = next(make_scenarios())
        first = next(iter(instances(deck)))
        with self.assertRaisesRegex(ValueError, "conservation"):
            Replay(deck, scenario, [first] * len(instances(deck)), [])
        trace = dict(METADATA, deck=deck["id"], scenario=scenario["id"], game_version_override=True)
        trace["game_version"] = "other"
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED"):
            verify(deck, scenario, trace)

    def test_every_authored_trace_replays_and_covers_requested_matrix(self):
        decks = {deck["id"]: deck for deck in make_decks()}
        scenarios = {scenario["id"]: scenario for scenario in make_scenarios()}
        count = Counter()
        plans = read(LIBRARY / "replays" / "authored-plans.json")
        for plan in plans:
            deck = decks[plan["deck"]]
            for scenario_id in plan.get("scenarios", scenarios):
                scenario = scenarios[scenario_id]
                trace = compile_plan(deck, scenario, plan)
                output = verify(deck, scenario, trace)
                count[deck["id"], scenario_id, plan["draw"]] += 1
                self.assertEqual(output["totals"]["hp_lost"] - output["totals"]["hp_recovered"],
                                 output["totals"]["net_hp_lost"])
                self.assertEqual(output["total_damage"], sum(row["damage"] for row in output["turns"]))
                self.assertEqual(output["turns_observed"], len(trace["turns"]))
        self.assertEqual(len(count), 12 * 5 * 3)
        self.assertEqual(sum(count.values()), 182)
