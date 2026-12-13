import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from balance import inspect_custom, route
from balance_data import load_custom, pool_stats, vanilla_cards
from balance_ledger import ledger
from update import load

FIXTURES = ROOT / "tests/fixtures"


class ImportTest(unittest.TestCase):
    def test_formats_and_unknowns(self):
        cases = {
            "json": '[{"id":"PULSE","cost":"X","type":"Attack","damage":5}]',
            "md": "| ID | Energy | Type | Damage |\n| --- | --- | --- | --- |\n| PULSE | X | Attack | 5 |",
            "html": "<table><tr><th>ID</th><th>Energy</th><th>Type</th><th>Damage</th></tr>"
                    "<tr><td>PULSE</td><td>X</td><td>Attack</td><td>5</td></tr></table>",
        }
        with tempfile.TemporaryDirectory() as directory:
            for suffix, contents in cases.items():
                with self.subTest(suffix=suffix):
                    path = Path(directory) / f"input.{suffix}"
                    path.write_text(contents, encoding="utf-8")
                    actual = load_custom(path)["cards"]
                    self.assertEqual(pool_stats(actual)["cost"], {"X": 1})
                    self.assertEqual(actual[0]["damage"], 5)
                    self.assertEqual(actual[0]["block"], "UNKNOWN")

    def test_bad_types_duplicate_ids_and_dangling_starters(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for item in (
                [{"name":"Card","cost": True}],
                [{"id":"my_card"},{"id":"MyCard"}],
                {"cards":[{"id":"MY_CARD"}],"starter_deck":["WRONG"]},
            ):
                path.write_text(json.dumps(item), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_custom(path)

    def test_version_gate_reference_ranking_and_cs_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            path.write_text('[{"id":"TEST","cost":1,"rarity":"Basic","type":"Attack","damage":6}]')
            source = path.with_suffix(".cs")
            source.write_text("// base(0, CardType.Skill, CardRarity.Rare)\n"
                              "public Test() : base(2, CardType.Attack, CardRarity.Basic) {}\n"
                              "protected override Task OnPlay() => Hit(new DamageVar(7));")
            result = inspect_custom(path, True, [f"TEST={source}"], 5, "v0.111.1", "vanilla_solo")
            self.assertIn("STRIKE_IRONCLAD", [row["id"] for row in result["references"]["TEST"]])
            self.assertEqual(result["source_comparison"][0]["differences"], {"cost":[1,2],"damage":[6,7]})
            self.assertEqual(result["source_comparison"][0]["override_methods"], [{"name":"OnPlay","line":3}])
            self.assertEqual(result["source_comparison"][0]["runtime"], "UNKNOWN")
            mismatch = inspect_custom(path, True, [], 3, "v0.114.0", "vanilla_solo")
            self.assertEqual(mismatch["references"], {})


class LedgerTest(unittest.TestCase):
    def test_research_sequences_and_pinned_source_terms(self):
        cards = {row["id"]: row for row, _ in vanilla_cards()}
        self.assertEqual(cards["BLADE_DANCE"]["vars"]["Cards"], 3)
        self.assertEqual(cards["SHIV"]["damage"], 4)
        self.assertEqual(cards["ACCURACY"]["vars"]["AccuracyPower"], 4)
        self.assertEqual(cards["SECOND_WIND"]["vars"]["Block"], 5)
        self.assertEqual(cards["FEEL_NO_PAIN"]["vars"]["Power"], 3)
        self.assertEqual(cards["SACRIFICE"]["upgrade"]["changes"]["cost"], 0)
        for fixture, metric, amount in (("accuracy-shivs", "damage", 24),
                                         ("second-wind", "block", 24),
                                         ("sacrifice", "block", 60)):
            with self.subTest(fixture=fixture):
                spec = load(FIXTURES / f"{fixture}.json")
                value = ledger(spec)
                self.assertEqual(value["status"], "CALCULATED")
                self.assertEqual(value["totals"], {metric:amount})
                self.assertEqual(value["final"]["energy"], 0)
                self.assertFalse(value["repeatable_by_tracked_budget"])
        self.assertEqual(len(ledger(load(FIXTURES / "accuracy-shivs.json"))["resource_links"]), 3)

    def test_deficit_unknowns_and_order(self):
        spec = load(FIXTURES / "accuracy-shivs.json")
        spec["initial"]["energy"] = 0
        spec["steps"][0]["gain"]["energy"] = 3
        rejected = ledger(spec)
        self.assertEqual(rejected["steps"][0]["deficits"], {"energy":1})
        self.assertEqual(rejected["totals"], "UNKNOWN")
        spec["initial"]["energy"] = "UNKNOWN"
        self.assertEqual(ledger(spec)["status"], "UNKNOWN")
        spec["initial"]["energy"] = 1
        spec["initial"]["accuracy_bonus"] = "UNKNOWN"
        self.assertEqual(ledger(spec)["totals"], "UNKNOWN")

    def test_budgets_and_repeatability_are_distinct(self):
        spec = load(FIXTURES / "accuracy-shivs.json")
        spec["steps"] = [{"label":"Test caps", "evidence":["test premise"], "status":"ESTIMATED",
                          "spend":{"draw_budget":2,"stars":1}, "gain":{"draw_budget":2,"stars":4}}]
        spec["initial"] = {"draw_budget":2,"stars":2}
        plain = ledger(spec)
        self.assertEqual(plain["final"]["stars"], 5)
        self.assertTrue(plain["repeatable_by_tracked_budget"])
        self.assertEqual(plain["infinite"], "UNKNOWN")
        spec["caps"] = {"stars":3}
        self.assertEqual(ledger(spec)["final"]["stars"], 3)

    def test_cli_exports_and_preserves_existing_report(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "review"
            command = [sys.executable, "-B", str(ROOT / "scripts/balance.py"), "combo",
                       str(FIXTURES / "sacrifice.json"), "--out", str(out)]
            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(load(out / "report.json")["totals"], {"block":60})
            self.assertIn("Sacrifice", (out / "report.md").read_text(encoding="utf8"))
            self.assertIn("<!doctype html>", (out / "report.html").read_text(encoding="utf8"))
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)


class SkillTest(unittest.TestCase):
    def test_dispatch(self):
        self.assertEqual([Path(file).parent.name for file in route(["peak","cards","combos"])],
                         ["card-balance","combo-analysis","peak-power-analysis"])
        self.assertEqual([Path(file).parent.name for file in route(["identity"])], ["character-analysis"])
        self.assertEqual(len(route(["full"])), 7)
        for path in [*route(["full"]), ".agents/skills/balance-character/SKILL.md"]:
            name = Path(path).parent.name
            text = (ROOT / path).read_text(encoding="utf8")
            self.assertTrue(text.startswith(f"---\nname: {name}\ndescription:"))
            self.assertIn("\n---\n", text[4:])
