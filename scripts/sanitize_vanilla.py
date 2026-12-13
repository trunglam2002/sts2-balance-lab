"""Strip localization, asset links and raw descriptions from shareable vanilla tables."""
import re

from update import ROOT, UNKNOWN, dump, load

TEXT = {"description", "description_raw", "extra_card_text"}
OMIT = {"loss_text", "image_url", "beta_image_url", "flavor_text", "quotes"}


def strip(value):
    if isinstance(value, list):
        return [strip(row) for row in value]
    if isinstance(value, dict):
        return {key: UNKNOWN if key in TEXT else strip(entry)
                for key, entry in value.items() if key not in OMIT}
    return value


def main():
    for subtree in ("data/vanilla", "data/shared"):
        for path in (ROOT / subtree).rglob("*.json"):
            dump(path, strip(load(path)))
    bundle = ROOT / "export/database.json"
    dump(bundle, strip(load(bundle)))
    file = ROOT / "export/source_comparison.json"
    comparison = load(file)
    for table in comparison["tables"].values():
        for row in table["differences"]:
            if row["field"] == "description":
                row["codex"] = row["archive"] = "OMITTED"
    dump(file, comparison)
    for folder in (ROOT / "data/vanilla", ROOT / "export"):
        for path in folder.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            text = re.sub(r"^- \d+/\d+ card .*\n", "", text, flags=re.M)
            path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
