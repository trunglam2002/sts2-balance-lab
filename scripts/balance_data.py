"""Import explicit card fields and compare them with the pinned vanilla snapshot."""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from update import ROOT, CHARACTERS, UNKNOWN, load, key

NUMERIC = ("cost", "star_cost", "damage", "block", "hit_count")
TEXT = ("id", "name", "type", "rarity", "description", "upgrade_description")
BOOLEAN = ("is_x_cost", "is_x_star_cost")
TABLE_FIELDS = set(NUMERIC + TEXT + BOOLEAN)
ALIASES = {"energy": "cost", "energy_cost": "cost", "stars": "star_cost",
           "card_type": "type", "card_id": "id", "upgrade": "upgrade_description"}


class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table = self.row = self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            if self.table is not None:
                raise ValueError("Nested tables are unsupported.")
            self.table = []
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
        elif tag == "br" and self.cell is not None:
            self.cell.append(" ")

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append("".join(self.cell).strip())
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.table.append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            self.tables.append(self.table)
            self.table = None


def markdown_tables(text):
    table = []
    fenced = None
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            if fenced is None:
                fenced = marker[1]
            elif marker[1][0] == fenced[0] and len(marker[1]) >= len(fenced):
                fenced = None
            continue
        if fenced:
            continue
        if line.strip().startswith("|") and line.strip().endswith("|"):
            row = [cell.strip().replace(r"\|", "|") for cell in
                   re.split(r"(?<!\\)\|", line.strip()[1:-1])]
            if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in row):
                table.append(row)
        elif table:
            yield table
            table = []
    if table:
        yield table


def table_records(tables):
    for table in tables:
        if not table:
            continue
        fields = [re.sub(r"\W+", "_", cell.lower()).strip("_") for cell in table[0]]
        fields = [ALIASES.get(field, field) for field in fields]
        if not {"id", "name"} & set(fields) or not (TABLE_FIELDS - {"id", "name"}) & set(fields):
            continue
        if len(set(fields)) != len(fields):
            raise ValueError("Duplicate table headers after normalization.")
        for row in table[1:]:
            if len(row) != len(fields):
                raise ValueError("Card table row has a different number of cells than the header.")
            yield dict(zip(fields, row))


def normalize_card(row, source):
    if not isinstance(row, dict):
        raise ValueError(f"{source}: card must be an object.")
    result = {field: row.get(field) for field in TEXT + NUMERIC + BOOLEAN}
    if isinstance(row.get("upgrade"), dict) and not result["upgrade_description"]:
        result["upgrade_description"] = row["upgrade"].get("description")
    for field in result:
        if result[field] in (None, "", UNKNOWN):
            result[field] = UNKNOWN
    for field in TEXT:
        if not isinstance(result[field], str):
            raise ValueError(f"{source}: {field} must be text.")
    if result["name"] == UNKNOWN and result["id"] == UNKNOWN:
        raise ValueError(f"{source}: card needs an ID or name.")
    if result["id"] == UNKNOWN:
        result["id"] = re.sub(r"[^A-Z0-9]+", "_", result["name"].upper()).strip("_")
    if not key(result["id"]):
        raise ValueError(f"{source}: invalid card ID.")
    for field in NUMERIC:
        item = result[field]
        if field in ("cost", "star_cost") and isinstance(item, str) and item.upper() == "X":
            result[field] = UNKNOWN
            result["is_x_cost" if field == "cost" else "is_x_star_cost"] = True
            continue
        if isinstance(item, str) and re.fullmatch(r"-?\d+", item):
            item = int(item)
        if item != UNKNOWN and type(item) is not int:
            raise ValueError(f"{source}: {field} must be an integer or UNKNOWN.")
        result[field] = item
    for field in BOOLEAN:
        item = result[field]
        if isinstance(item, str) and item.lower() in ("true", "false"):
            item = item.lower() == "true"
        if item != UNKNOWN and type(item) is not bool:
            raise ValueError(f"{source}: {field} must be boolean or UNKNOWN.")
        result[field] = item
    if any(type(result[f]) is int and result[f] < 0 for f in ("damage", "block", "hit_count")):
        raise ValueError(f"{source}: damage, block and hit_count must be nonnegative.")
    for field, x_field in (("cost", "is_x_cost"), ("star_cost", "is_x_star_cost")):
        if result[x_field] is True and type(result[field]) is int and result[field] >= 0:
            raise ValueError(f"{source}: {field} cannot be fixed and X simultaneously.")
    result["source_attributes"] = {field: value for field, value in row.items()
                                   if field not in TEXT + NUMERIC + BOOLEAN}
    result["source"] = source
    return result


def load_custom(path):
    text = path.read_text(encoding="utf-8-sig")
    meta = {}
    if path.suffix.lower() == ".json":
        document = json.loads(text)
        if not isinstance(document, (list, dict)):
            raise ValueError("JSON must be a card array or character object.")
        if isinstance(document, dict):
            meta = {k: v for k, v in document.items() if k != "cards"}
        rows = document["cards"] if isinstance(document, dict) else document
    elif path.suffix.lower() in (".html", ".htm"):
        parser = Tables()
        parser.feed(text)
        parser.close()
        rows = list(table_records(parser.tables))
    elif path.suffix.lower() == ".md":
        rows = list(table_records(markdown_tables(text)))
    else:
        raise ValueError("Input must be JSON, HTML or Markdown.")
    if not isinstance(rows, list) or not rows:
        raise ValueError("No structured card rows found.")
    cards = [normalize_card(row, f"{path}#cards/{i}") for i, row in enumerate(rows)]
    ids = Counter(key(c["id"]) for c in cards)
    duplicates = [card_id for card_id, count in ids.items() if count > 1]
    if duplicates:
        raise ValueError(f"Duplicate card IDs: {', '.join(duplicates)}")
    for field in ("name", "game_version", "scope"):
        if field in meta and not isinstance(meta[field], str):
            raise ValueError(f"{field} metadata must be text.")
    if "starter_deck" in meta:
        deck = meta["starter_deck"]
        if not isinstance(deck, list) or any(not isinstance(ref, str) or key(ref) not in ids for ref in deck):
            raise ValueError("starter_deck must be a list of known card IDs.")
    return {"schema_version": 1, "character": meta, "cards": cards}


def pool_stats(cards):
    stats = {field: dict(sorted(Counter(str(c[field]) for c in cards).items()))
             for field in ("rarity", "cost", "type")}
    stats["cost"] = dict(sorted(Counter("X" if c["is_x_cost"] is True else str(c["cost"])
                                         for c in cards).items()))
    return stats


def vanilla_cards():
    for path in [*(ROOT / "data/vanilla" / name / "cards.json" for name in CHARACTERS),
                 ROOT / "data/shared/colorless_cards.json", ROOT / "data/shared/other_cards.json"]:
        for row in load(path):
            yield row, path.relative_to(ROOT).as_posix()


def candidates(card, vanilla, limit=3):
    rows = []
    for other, path in vanilla:
        matched = {}
        for field in ("type", "rarity", "cost", "star_cost", "damage", "block", "hit_count"):
            a, b = card.get(field, UNKNOWN), other.get(field, UNKNOWN)
            if a == UNKNOWN or b == UNKNOWN:
                continue
            if field in ("cost", "star_cost") and (a < 0 or b < 0):
                continue
            matched[field] = [a, b]
        if not matched:
            continue
        mismatches = sum(a != b for a, b in matched.values())
        cost_delta = abs(matched["cost"][0] - matched["cost"][1]) if "cost" in matched else 0
        rank = (matched.get("type", [None, None])[0] != matched.get("type", [None, None])[1],
                mismatches + (7 - len(matched)) / 2, cost_delta, -len(matched), other["id"])
        rows.append((rank, {"id": other["id"], "pool": other["color"], "source": f'{path}#{other["id"]}',
                           "fields": matched, "description": other["description"],
                           "upgrade": other["upgrade"]}))
    return [row for _, row in sorted(rows, key=lambda item: item[0])[:limit]]


def compare_cs(card, path):
    """Recognize one narrow constructor signature; preserve hooks for manual review."""
    text = path.read_text(encoding="utf-8-sig")
    # Review only code, excluding ordinary strings and comments.
    code = re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|@"(?:[^"]|"")*"|"(?:\\.|[^"\\])*"', lambda match: " " + "\n" * match[0].count("\n"), text)
    matches = list(re.finditer(r"\bbase\s*\(\s*(-?\d+)\s*,\s*CardType\.(\w+)\s*,\s*CardRarity\.(\w+)\b", code))
    found = dict(zip(("cost", "type", "rarity"), (int(matches[0][1]), matches[0][2], matches[0][3]))) if len(matches) == 1 else {}
    for field, symbol in (("damage", "DamageVar"), ("block", "BlockVar")):
        occurrences = re.findall(rf"\bnew\s+{symbol}\s*\(\s*(\d+)\s*[,)]", code)
        if len(occurrences) == 1:
            found[field] = int(occurrences[0])
    hooks = [{"name": match[1], "line": code[:match.start()].count("\n") + 1}
             for match in re.finditer(r"\boverride\s+[\w.<>]+\s+(\w+)\s*\(", code)]
    differences = {}
    for field, value in found.items():
        current = card[field]
        if current != UNKNOWN and str(current).casefold() != str(value).casefold():
            differences[field] = [current, value]
    return {"card_id": card["id"], "source": str(path), "literals": found,
            "differences": differences, "runtime": UNKNOWN, "override_methods": hooks,
            "constructor_line": code[:matches[0].start()].count("\n") + 1 if len(matches) == 1 else UNKNOWN,
            "status": "ESTIMATED" if found else UNKNOWN}
