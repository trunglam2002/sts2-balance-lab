"""Exercise a generic adapter, paired runs, patch reuse and report export."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from custom_benchmark import LIBRARY
from update import dump, load

ADAPTER = """
from vanilla_replay import VanillaReplay, card

class Adapter(VanillaReplay):
    character = 'fixture'
    relic = 'FIXTURE_RELIC'
    catalog = {}

card(Adapter.catalog, 'PULSE', 'Attack', 1, ('hit', DAMAGE), target='single')
"""


class CustomBenchmarkTest(unittest.TestCase):
    def test_baseline_and_patch_cli(self):
        library = load(LIBRARY / "vanilla-benchmark.json")
        group = next(row for row in library["seeded_groups"]
                     if row["policy"] == "search" and row["tier"] == "C"
                     and row["hp_profile"] == "normalized")
        deck = next(row for row in library["decks"] if row["id"] == group["deck"])
        deck = dict(deck, id="fixture-late", character="fixture",
                    starting_relic="FIXTURE_RELIC", additional_relics=[],
                    core_cards=["PULSE"], cards=[dict(id="PULSE", count=10, upgrade=0)])
        plan = dict(name="Fixture", starting_hp=75, cases=[dict(deck=deck, reference=group["bundle_key"])])
        with tempfile.TemporaryDirectory(prefix="balance test ") as temp:
            work = Path(temp)
            dump(work / "plan.json", plan)
            for name, damage in [("base", 6), ("patch", 12)]:
                adapter = work / f"{name}.py"
                adapter.write_text(ADAPTER.replace("DAMAGE", str(damage)), encoding="utf-8")
                command = [sys.executable, "-B", str(ROOT / "scripts/custom_benchmark.py"), "plan.json",
                           "--adapter", adapter.name, "--out", name]
                if name == "patch":
                    command += ["--baseline", "base/report.json", "--change", "Increase Pulse damage"]
                result = subprocess.run(command, cwd=work, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((work / name / "report.html").is_file())
                self.assertTrue((work / name / "report.md").is_file())
            baseline = load(work / "base/report.json")
            patch = load(work / "patch/report.json")
            self.assertEqual(patch["baseline_adapter_sha256"], baseline["adapter_sha256"])
            case = patch["cases"][0]
            self.assertEqual([r["trace"]["seed"] for r in case["runs"]], group["seeds"])
            comparison = case["patch_comparison"]
            self.assertGreater(comparison["after"]["observed_peak_hit_damage"],
                               comparison["before"]["observed_peak_hit_damage"])
