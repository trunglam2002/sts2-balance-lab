"""Verify the shipped database, source metadata and Phase 7 replay bundles."""
from collections import defaultdict
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from custom_benchmark import LIBRARY
from ironclad_replay import Replay, verify as verify_ironclad
from update import ROOT, config, inputs, load
from vanilla_calibration import ENGINES, aggregate
from vanilla_replay import verify
from benchmark_metrics import normalize


class ReleaseDataTest(unittest.TestCase):
    def test_skill_frontmatter_and_document_links(self):
        skills = ROOT / ".agents/skills"
        for file in skills.glob("*/SKILL.md"):
            text = file.read_text(encoding="utf-8")
            self.assertRegex(text, rf"\A---\nname: {file.parent.name}\ndescription: \S[^\n]*\n---\n")
        self.assertTrue((skills / "balance-character/SKILL.md").is_file())
        for file in ROOT.rglob("*.md"):
            if (file.relative_to(ROOT).parts[0] == "templates"
                    or file.relative_to(ROOT).parts[:2] == ("data", "custom")
                    or file.relative_to(ROOT).parts[0] == "reports"):
                continue
            for target in re.findall(r"\]\(([^\s)]+)", file.read_text(encoding="utf-8-sig")):
                if ":" not in target and not target.startswith("#"):
                    self.assertTrue((file.parent / target.split("#")[0]).exists(), (file, target))

    def test_normalized_tables_and_manifest(self):
        database = load(ROOT / "export/database.json")
        manifest = load(ROOT / "data/manifest.json")
        self.assertEqual(database["manifest"], manifest)
        self.assertEqual((manifest["game_version"], manifest["build_id"]), ("v0.111.1", "26655341"))
        self.assertEqual({name: row["url"] for name, row in manifest["files"].items()}, inputs(config()))
        for row in manifest["files"].values():
            self.assertRegex(row["sha256"], r"^[a-f0-9]{64}$")
        for character, records in database["characters"].items():
            for table, value in records.items():
                self.assertEqual(value, load(ROOT / "data/vanilla" / character / f"{table}.json"))
            for table, starter in (("cards", "cards"), ("relics", "relics")):
                ids = {row["id"] for row in records[table]}
                self.assertTrue(set(records["starter_deck"][starter]) <= ids)
        for table, value in database["shared"].items():
            self.assertEqual(value, load(ROOT / "data/shared" / f"{table}.json"))

    def test_seeded_bundles_replay_and_aggregate(self):
        index = load(LIBRARY / "vanilla-benchmark.json")
        decks = {deck["id"]: deck for deck in index["decks"]}
        scenarios = {scenario["id"]: scenario for scenario in index["scenarios"]}
        groups = defaultdict(list)
        for group in index["seeded_groups"]:
            groups[group["bundle"]].append(group)
        count = 0
        self.assertEqual(set(index["tiers"]), {"A", "B", "C"})
        self.assertEqual(len(decks), 120)
        self.assertEqual(len(index["seeded_groups"]), 900)
        for path, rows in groups.items():
            bundle = load(LIBRARY / path)
            self.assertEqual(set(bundle), {row["bundle_key"] for row in rows})
            for group in rows:
                deck = decks[group["deck"]]
                engine = ENGINES[group["character"]]
                scenario = dict(scenarios[group["scenario"]], player=group["player"])
                samples = bundle[group["bundle_key"]]
                self.assertEqual([s["trace"]["seed"] for s in samples], group["seeds"])
                metrics = []
                for sample in samples:
                    trace = sample["trace"]
                    strategy = group["policy"]
                    if strategy == "legacy" and engine is not Replay:
                        strategy = "package-policy"
                    self.assertEqual((trace["hp_profile"], trace["strategy"]),
                                     (group["hp_profile"], strategy))
                    result = (verify_ironclad(deck, scenario, trace) if engine is Replay
                              else verify(engine, deck, scenario, trace))
                    item = normalize(result)
                    self.assertEqual(item, sample["metrics"], group["bundle_key"])
                    metrics.append(item)
                for key, value in aggregate(metrics).items():
                    self.assertEqual(group[key], value, group["bundle_key"])
                count += len(samples)
        self.assertEqual(count, 6200)
