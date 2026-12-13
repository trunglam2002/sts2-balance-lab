"""Validate generated tables against schema, raw coverage and references."""
from collections import Counter
import argparse

from update import (CHARACTERS, RAW, ROOT, UNKNOWN, config, digest, index, key, load,
                    source_tables, card, relic, compare)

DATA = ROOT / "data"
CARD_TABLES = [f"vanilla/{name}/cards" for name in CHARACTERS] + [
    "shared/colorless_cards", "shared/other_cards"]
RELIC_TABLES = [f"vanilla/{name}/relics" for name in CHARACTERS] + [
    "shared/relics", "shared/other_relics"]
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool,
         "array": list, "object": dict}


def schema_errors(value, schema, path, definitions):
    if "$ref" in schema:
        return schema_errors(value, definitions[schema["$ref"].rsplit("/", 1)[-1]], path, definitions)
    if "anyOf" in schema:
        if all(schema_errors(value, option, path, definitions) for option in schema["anyOf"]):
            return [f"{path} has invalid type/value"]
        return []
    if "const" in schema and value != schema["const"]:
        return [f"{path} expected {schema['const']!r}"]
    if "type" in schema:
        expected = TYPES[schema["type"]]
        permitted = expected if isinstance(expected, tuple) else (expected,)
        if type(value) not in permitted:
            return [f"{path} expected {schema['type']}"]
    errors = []
    if isinstance(value, dict):
        for field in schema.get("required", []):
            if field not in value:
                errors.append(f"{path}.{field} missing")
        for field, rule in schema.get("properties", {}).items():
            if field in value:
                errors.extend(schema_errors(value[field], rule, f"{path}.{field}", definitions))
    if isinstance(value, list) and "items" in schema:
        for i, row in enumerate(value):
            errors.extend(schema_errors(row, schema["items"], f"{path}[{i}]", definitions))
    return errors


def duplicates(rows):
    return [identifier for identifier, count in Counter(key(row["id"]) for row in rows).items() if count > 1]


def check():
    spec = config()
    manifest = load(DATA / "manifest.json")
    tables = source_tables(spec)
    errors, warnings = [], []
    if manifest["game_version"] != spec["codex"]["game_version"] or manifest["sources"] != spec:
        errors.append("Snapshot metadata differs from the source lock.")
    for name, entry in manifest["files"].items():
        if not (RAW / name).is_file() or digest(RAW / name) != entry["sha256"]:
            errors.append(f"Raw checksum mismatch: {name}")
    from update import inputs
    if {name: row["url"] for name, row in manifest["files"].items()} != inputs(spec):
        errors.append("Raw file inventory differs from the source lock.")
    for table in ("cards", "relics"):
        if digest(RAW / f"archive/{table}.json") != digest(RAW / f"archive/history/{table}.json"):
            warnings.append(f"Archive {table} is different from its versioned history copy.")
    curated = load(ROOT / "sources/mechanics.json")
    if curated["game_version"] != manifest["game_version"]:
        errors.append("Curated mechanics version differs from benchmark.")
    definitions = load(ROOT / "sources/records.schema.json")["$defs"]
    catalog = {}
    bundle = load(ROOT / "export/database.json")
    if bundle["manifest"] != manifest:
        errors.append("Export manifest differs from data manifest.")
    for paths, kind in ((CARD_TABLES, "card"), (RELIC_TABLES, "relic")):
        table = kind + "s"
        actual = []
        for path in paths:
            rows = load(DATA / f"{path}.json")
            errors.extend(schema_errors(rows, {"type": "array", "items": definitions[kind]}, path, definitions))
            if path.startswith("shared/"):
                exported = bundle["shared"][path.split("/")[-1]]
            else:
                exported = bundle["characters"][path.split("/")[1]][table]
            if rows != exported:
                errors.append(f"{path} differs from export.")
            actual.extend(rows)
        if errors:
            return errors, warnings
        source = [r for r in tables[table] if not r.get("multiplayer_only")
                  and r.get("color", r.get("pool")) != "fool"]
        for label, rows in (("raw", tables[table]), ("normalized", actual)):
            errors.extend(f"{label} {table}: duplicate {identifier}" for identifier in duplicates(rows))
        expected = index([card(r, curated["card_evidence"].get(r["id"])) if kind == "card" else relic(r) for r in source])
        observed = catalog[table] = index(actual)
        errors.extend(f"{table}: missing {expected[k]['id']}" for k in sorted(expected.keys() - observed.keys()))
        errors.extend(f"{table}: unexpected {observed[k]['id']}" for k in sorted(observed.keys() - expected.keys()))
        errors.extend(f"{table}: changed {expected[k]['id']}" for k in sorted(expected.keys() & observed.keys())
                      if expected[k] != observed[k])
    for name, rows in tables.items():
        if name in ("cards", "relics", "characters"):
            catalog.setdefault(name, index(rows))
            continue
        local = load(DATA / "shared" / f"{name}.json")
        errors.extend(f"{name}: duplicate {identifier}" for identifier in duplicates(local))
        expected = rows
        if name == "potions":
            expected = [r for r in rows if r.get("pool") != "fool" and not r.get("multiplayer_only")]
        if local != expected or bundle["shared"][name] != local:
            errors.append(f"{name}: normalized shared table differs from raw or export.")
        catalog[name] = index(local)
    raw_cards = index(tables["cards"])
    for identifier in curated["card_evidence"]:
        if key(identifier) not in catalog["cards"]:
            errors.append(f"Curated card evidence has no in-scope card: {identifier}")
    for name in CHARACTERS:
        folder = DATA / "vanilla" / name
        starter = load(folder / "starter_deck.json")
        mechanics = load(folder / "mechanics.json")
        for record, filename in ((starter, "starter_deck"), (mechanics, "mechanics")):
            bad = schema_errors(record, definitions[filename], f"{name}/{filename}", definitions)
            errors.extend(bad)
            if record != bundle["characters"][name][filename]:
                errors.append(f"{name}/{filename} differs from export.")
            if bad:
                return errors, warnings
        raw = catalog["characters"][key(name)]
        if [key(x) for x in starter["cards"]] != list(map(key, raw["starting_deck"])):
            errors.append(f"{name}: starter cards differ from raw.")
        if [key(x) for x in starter["relics"]] != list(map(key, raw["starting_relics"])):
            errors.append(f"{name}: starter relics differ from raw.")
        if not starter["cards"] or not starter["relics"]:
            errors.append(f"{name}: empty starter kit.")
        for filename, field in (("cards", "color"), ("relics", "pool")):
            actual = load(folder / f"{filename}.json")
            if not actual or any(row[field] != name for row in actual):
                errors.append(f"{name}/{filename}: missing or incorrect pool.")
        for table in ("cards", "relics"):
            for ref in starter[table]:
                if key(ref) not in catalog[table]:
                    errors.append(f"{name}: unknown starter {table} ID {ref}")
        if mechanics["game_version"] != manifest["game_version"]:
            errors.append(f"{name}: mechanics version mismatch.")
        for table, refs in (("cards", mechanics["token_ids"]), ("powers", mechanics["power_ids"])):
            errors.extend(f"{name}: missing {table} ID {ref}" for ref in refs if key(ref) not in catalog[table])
        for rule in mechanics["rules"]:
            for ref in rule["evidence"]:
                table, _, identifier = ref.partition(":")
                if key(identifier) not in catalog.get(table, {}):
                    errors.append(f"{name}: unknown mechanics evidence {ref}")
    for row in catalog["cards"].values():
        upgrade = row["upgrade"]
        if upgrade["description"] == UNKNOWN and upgrade["changes"] != UNKNOWN:
            warnings.append(f"{row['id']}: upgrade delta exists; upgraded description UNKNOWN")
        elif upgrade["description"] == UNKNOWN and row["rarity"] in ("Basic", "Common", "Uncommon", "Rare"):
            warnings.append(f"{row['id']}: upgrade description and delta UNKNOWN")
        for ref in row["spawns_cards"] if isinstance(row["spawns_cards"], list) else []:
            if key(ref) not in catalog["cards"]:
                status = "outside Solo cohort" if key(ref) in raw_cards else "unresolved upstream"
                warnings.append(f"{row['id']}: card reference {ref} {status}")
        for effect in row["powers_applied"] if isinstance(row["powers_applied"], list) else []:
            ref = effect.get("power_key") or effect.get("power")
            if isinstance(ref, str) and key(ref) not in catalog["powers"]:
                warnings.append(f"{row['id']}: power reference {ref} unresolved")
    for row in catalog["monsters"].values():
        if not row.get("attack_pattern"):
            warnings.append(f"{row['id']}: attack pattern UNKNOWN")
        if row.get("min_hp") is None:
            warnings.append(f"{row['id']}: base minimum HP UNKNOWN")
        for ref in row.get("encounters") or []:
            if key(ref["encounter_id"]) not in catalog["encounters"]:
                warnings.append(f"{row['id']}: encounter {ref['encounter_id']} unresolved")
    for row in catalog["encounters"].values():
        for ref in row.get("monsters") or []:
            if key(ref["id"]) not in catalog["monsters"]:
                warnings.append(f"{row['id']}: monster {ref['id']} unresolved")
    diff = load(ROOT / "export/source_comparison.json")
    archive = {name: load(RAW / "archive" / f"{name}.json") for name in ("cards", "relics", "characters")}
    if diff != compare(tables, archive, spec):
        errors.append("Cross-source comparison is stale.")
    if diff["archive_table_versions"]["characters"] == UNKNOWN:
        warnings.append("Archive character table version UNKNOWN; starter comparison is provisional.")
    if not diff["same_version"]:
        warnings.append(f'Cross-version comparison: {diff["codex_version"]} vs {diff["archive_version"]}')
    return errors, warnings


def write_report(stats, comparison, errors, warnings):
    manifest = load(DATA / "manifest.json")
    shared = load(ROOT / "export/database.json")["shared"]
    lines = ["# Data quality report", "",
             f'Phạm vi Vanilla Solo, Codex {manifest["game_version"]}, build {manifest["build_id"]}.',
             f'Thu thập {manifest["collected_at_utc"]}.', "",
             f"Validator ghi nhận **{len(errors)} lỗi** và **{len(warnings)} quan sát**.", "",
             "| Nhân vật | Card Solo | Relic theo pool | Card đầu run | Có mô tả nâng cấp |",
             "| --- | ---: | ---: | ---: | ---: |"]
    lines.extend(f"| {name} | {cards} | {relics} | {deck} | {upgrades}/{cards} |"
                 for name, cards, relics, deck, upgrades in stats)
    total = sum(row[1] for row in stats)
    covered = sum(row[4] for row in stats)
    lines.extend(["", f"Mô tả nâng cấp có ở {covered}/{total} card nhân vật ({covered / total:.1%}).",
                  f'Snapshot lọc {len(manifest["excluded_cards"])} card ngoài phạm vi.',
                  "", "## Dữ liệu dùng chung", ""])
    lines.extend(f"- {name} · {len(rows)} bản ghi" for name, rows in shared.items())
    lines.extend(["", "## Đối chiếu nguồn", "",
                  f'Codex {comparison["codex_version"]} và Archive {comparison["archive_version"]}.',
                  "Card và relic Archive được đối chiếu với bản lịch sử theo phiên bản. Bảng character Archive có phiên bản riêng UNKNOWN.",
                  "Chênh lệch theo trường có thể phản ánh cách trích xuất hoặc quy ước phân loại pool.", "",
                  "| Bảng nguồn | Chỉ Codex | Chỉ Archive | Chênh lệch trường |",
                  "| --- | ---: | ---: | ---: |"])
    for table, diff in comparison["tables"].items():
        lines.append(f'| {table} | {len(diff["only_codex"])} | {len(diff["only_archive"])} | {len(diff["differences"])} |')
    lines.extend(["", "## Quan sát từ validator", ""])
    lines.extend(f"- {message}" for message in errors + warnings)
    (ROOT / "docs/DATA_QUALITY_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="return nonzero for observations as well")
    args = parser.parse_args()
    try:
        errors, warnings = check()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}")
        return 1
    for label, rows in (("ERROR", errors), ("OBSERVATION", warnings)):
        for row in rows:
            print(f"{label}: {row}")
    print(f"{len(errors)} errors, {len(warnings)} observations")
    return int(bool(errors or (args.strict and warnings)))


if __name__ == "__main__":
    raise SystemExit(main())
