"""Import one pinned STS2 snapshot and build an auditable Solo reference."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
UNKNOWN = "UNKNOWN"
CHARACTERS = ("ironclad", "silent", "defect", "regent", "necrobinder")
TABLES = ("cards", "relics", "characters", "potions", "monsters", "encounters",
          "powers", "keywords", "orbs", "intents", "afflictions", "ascensions", "glossary")
ARCHIVE_TABLES = ("cards", "relics", "characters", "mechanics")
MARKUP = re.compile(r"\[/?[a-zA-Z][a-zA-Z0-9_]*(?:=[^\]]+)?\]")


def load(path):
    return json.loads(path.read_bytes())


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def config():
    return load(ROOT / "sources/snapshot.json")


def inputs(spec):
    codex = spec["codex"]
    archive = spec["archive"]
    version = codex["game_version"]
    base = "https://raw.githubusercontent.com/"
    c = f'{base}ptrlrd/spire-codex/{codex["commit"]}'
    a = f'{base}nkhoit/spire-archive/{archive["commit"]}'
    files = {f"{version}/{name}.json": f'{c}/{codex["data_path"]}/{name}.json' for name in TABLES}
    files[f"{version}/extraction.json.gz"] = f"{c}/extraction-manifests/{version}.json.gz"
    files[f"{version}/LICENSE.md"] = f"{c}/LICENSE.md"
    files.update({f"archive/{name}.json": f"{a}/data/sts2/{name}.json" for name in ARCHIVE_TABLES})
    history_version = archive["game_version"].removeprefix("v")
    for name in ("cards", "relics"):
        files[f"archive/history/{name}.json"] = f"{a}/data/sts2/history/{history_version}/{name}.json"
    files["archive-versions.json"] = f"{a}/data/sts2/history/versions.json"
    return files


def fetch(item):
    file, url = item
    path = RAW / file
    path.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(Request(url, headers={"User-Agent": "STS2-Balance-Lab"}), timeout=45) as response:
        body = response.read()
    if file.endswith(".json"):
        json.loads(body)
    if file.endswith(".gz"):
        json.loads(gzip.decompress(body))
    temp = path.with_suffix(path.suffix + ".download")
    temp.write_bytes(body)
    temp.replace(path)


def key(value):
    return re.sub(r"[^A-Z0-9]", "", value.upper())


def index(rows):
    return {key(row["id"]): row for row in rows}


def value(row, field):
    result = row.get(field)
    return UNKNOWN if result is None or result == "" else result


def description(text):
    if text is None:
        return UNKNOWN
    return " ".join(MARKUP.sub("", text).split())


def source_tables(spec):
    return {name: load(RAW / spec["codex"]["game_version"] / f"{name}.json") for name in TABLES}


def card(row, evidence=None):
    result = {k: value(row, k) for k in ("name", "description", "description_raw", "cost",
              "is_x_cost", "star_cost", "is_x_star_cost", "target", "color", "damage", "block",
              "hit_count", "powers_applied", "cards_draw", "energy_gain", "hp_loss", "keywords",
              "tags", "spawns_cards", "vars", "can_be_generated_in_combat", "type_variants")}
    result.update(id=row["id"], type=value(row, "type_key"), rarity=value(row, "rarity_key"),
                  multiplayer_only=row.get("multiplayer_only", False),
                  upgrade={"description": value(row, "upgrade_description"),
                           "changes": value(row, "upgrade")},
                  conditions=UNKNOWN, triggers=UNKNOWN, scaling_formula=UNKNOWN, execution_logic=UNKNOWN)
    result.update(evidence or {})
    return result


def relic(row):
    return {field: value(row, field) for field in
            ("id", "name", "description", "description_raw", "rarity_key", "pool", "merchant_price", "notes")}


def compare(tables, archive, spec):
    result = {
        "codex_version": spec["codex"]["game_version"],
        "archive_version": spec["archive"]["game_version"],
        "same_version": spec["codex"]["game_version"] == spec["archive"]["game_version"],
        "archive_table_versions": {"cards": spec["archive"]["game_version"],
                                   "relics": spec["archive"]["game_version"],
                                   "characters": UNKNOWN},
        "tables": {},
    }
    fields = {
        "cards": {"cost": "cost", "star_cost": "star_cost", "type_key": "type", "rarity_key": "rarity",
                  "color": "color", "description": "description"},
        "relics": {"rarity_key": "tier", "pool": "color", "description": "description"},
        "characters": {"starting_hp": "hp", "starting_gold": "starting_gold", "max_energy": "energy_per_turn",
                       "starting_deck": "starting_deck", "starting_relics": "starting_relic"},
    }
    for table, aliases in fields.items():
        left, right = index(tables[table]), index(archive[table])
        changes = []
        for identifier in sorted(left.keys() & right.keys()):
            for first, second in aliases.items():
                a, b = left[identifier].get(first), right[identifier].get(second)
                if first == "description":
                    a, b = description(a), description(b)
                if first == "starting_relics":
                    a, b = [key(x) for x in a], [key(b)]
                if first == "starting_deck":
                    a, b = sorted(map(key, a)), sorted(map(key, b))
                if a != b:
                    changes.append({"id": left[identifier]["id"], "field": first, "codex": a, "archive": b})
        result["tables"][table] = {
            "only_codex": [left[k]["id"] for k in sorted(left.keys() - right.keys())],
            "only_archive": [right[k]["id"] for k in sorted(right.keys() - left.keys())],
            "differences": changes,
        }
    return result


def build(spec, collected):
    tables = source_tables(spec)
    archive = {name: load(RAW / "archive" / f"{name}.json") for name in ARCHIVE_TABLES}
    mechanics = load(ROOT / "sources/mechanics.json")
    if mechanics["game_version"] != spec["codex"]["game_version"]:
        raise ValueError("Curated mechanics must be reviewed for the selected game version.")
    cards = [card(row, mechanics["card_evidence"].get(row["id"])) for row in tables["cards"] if not row.get("multiplayer_only") and row.get("color", row.get("pool")) != "fool"]
    relics = [relic(row) for row in tables["relics"] if not row.get("multiplayer_only") and row.get("color", row.get("pool")) != "fool"]
    card_ids, relic_ids = index(cards), index(relics)
    build_id = json.loads(gzip.decompress(
        (RAW / spec["codex"]["game_version"] / "extraction.json.gz").read_bytes()))["build_id"]
    if build_id != spec["codex"]["build_id"]:
        raise ValueError(f"Unexpected extraction build {build_id}")
    manifest = {
        "schema_version": 1, "scope": "vanilla_solo", "locale": "eng",
        "game_version": spec["codex"]["game_version"], "build_id": build_id,
        "sources": spec, "collected_at_utc": collected,
        "files": {file: {"url": url, "sha256": digest(RAW / file)} for file, url in inputs(spec).items()},
        "excluded_characters": [row["id"] for row in tables["characters"]
                                if row["id"].lower() not in CHARACTERS],
        "excluded_cards": [row["id"] for row in tables["cards"] if row.get("multiplayer_only") or row["color"] == "fool"],
        "excluded_relics": [row["id"] for row in tables["relics"] if row.get("multiplayer_only") or row["pool"] == "fool"],
    }
    data = ROOT / "data"
    export = ROOT / "export"
    bundle = {"manifest": manifest, "characters": {}, "shared": {}}
    stats = []
    for row in tables["characters"]:
        character = row["id"].lower()
        if character not in CHARACTERS:
            continue
        folder = data / "vanilla" / character
        owned_cards = [entry for entry in cards if entry["color"] == character]
        owned_relics = [entry for entry in relics if entry["pool"] == character]
        starter = {
            "character_id": row["id"], "starting_hp": value(row, "starting_hp"),
            "starting_gold": value(row, "starting_gold"), "max_energy": value(row, "max_energy"),
            "orb_slots": value(row, "orb_slots"),
            "cards": [card_ids.get(key(ref), {"id": ref})["id"] for ref in row["starting_deck"]],
            "relics": [relic_ids.get(key(ref), {"id": ref})["id"] for ref in row["starting_relics"]],
        }
        profile = dict(mechanics["characters"][character], game_version=manifest["game_version"])
        records = {"cards": owned_cards, "relics": owned_relics, "starter_deck": starter, "mechanics": profile}
        for filename, contents in records.items():
            dump(folder / f"{filename}.json", contents)
        bundle["characters"][character] = records
        total = len(owned_cards)
        upgrades = sum(c["upgrade"]["description"] != UNKNOWN for c in owned_cards)
        stats.append((character, total, len(owned_relics), len(starter["cards"]), upgrades))
        deck = ", ".join(f"{identifier} ×{count}" for identifier, count in Counter(starter["cards"]).items())
        summary = f'# {row["name"]}\n\nBuild {manifest["build_id"]} · {manifest["game_version"]} · Vanilla Solo\n\n'
        summary += f'{total} card theo pool, {len(owned_relics)} relic theo nhãn pool của nguồn.\n\n'
        summary += f'- HP đầu run {starter["starting_hp"]}, Gold {starter["starting_gold"]}, Energy {starter["max_energy"]}.\n'
        summary += f'- Deck đầu run gồm {deck}.\n- Relic đầu run {" / ".join(starter["relics"])}.\n'
        summary += f'- {upgrades}/{total} card có mô tả nâng cấp từ nguồn.\n\n'
        summary += "\n".join(f'- **{item["name"]}** · {item["rule"]}' for item in profile["rules"]) + "\n"
        (folder / "character_summary.md").write_text(summary, encoding="utf-8")
        export.mkdir(exist_ok=True)
        (export / f"{character}.md").write_text(summary, encoding="utf-8")
    shared = {name: tables[name] for name in TABLES if name not in ("cards", "relics", "characters")}
    shared["potions"] = [r for r in shared["potions"] if r.get("pool") != "fool" and not r.get("multiplayer_only")]
    shared["colorless_cards"] = [c for c in cards if c["color"] == "colorless"]
    shared["other_cards"] = [c for c in cards if c["color"] not in (*CHARACTERS, "colorless")]
    shared["relics"] = [r for r in relics if r["pool"] == "shared"]
    shared["other_relics"] = [r for r in relics if r["pool"] not in (*CHARACTERS, "shared")]
    for name, rows in shared.items():
        dump(data / "shared" / f"{name}.json", rows)
    bundle["shared"] = shared
    dump(data / "manifest.json", manifest)
    dump(export / "database.json", bundle)
    comparison = compare(tables, archive, spec)
    dump(export / "source_comparison.json", comparison)
    return stats, comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="fetch all files pinned in sources/snapshot.json")
    args = parser.parse_args()
    spec = config()
    stamp = RAW / "collection.json"
    if args.download:
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(fetch, inputs(spec).items()))
        dump(stamp, {"collected_at_utc": datetime.now(timezone.utc).isoformat(),
                     "sha256": {name: digest(RAW / name) for name in inputs(spec)}})
    collection = load(stamp)
    if collection["sha256"] != {name: digest(RAW / name) for name in inputs(spec)}:
        parser.exit(1, "Raw input changed since collection. Re-download the locked snapshot.\n")
    from validate import check, write_report
    stats, comparison = build(spec, collection["collected_at_utc"])
    errors, warnings = check()
    write_report(stats, comparison, errors, warnings)
    for name in ("GAME_MECHANICS.md", "DATA_QUALITY_REPORT.md", "KNOWN_LIMITATIONS.md", "DATA_SCHEMA.md", "DATA_SOURCES.md"):
        (ROOT / "export" / name).write_bytes((ROOT / "docs" / name).read_bytes())
    print(f"{len(errors)} errors, {len(warnings)} observations")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
