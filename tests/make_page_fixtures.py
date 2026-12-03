"""Make the page fixtures used by test_page_parsing.py from saved page sources.

The scraper saves a script page's source in logs/debug/ when a title does not
match. Seven of those pages show a full script header. A fixture keeps the
text entries the parser reads, in page order:

- everything above the reviews: header, rating block and recommended scripts;
- the second copy of the header that page sources contain;
- the tag lines of posts further down ("古风 阵营 欢乐 新手"), which the old
  parser took for the script's tags.

Synopses, role cards, the creator's note, reviews, posts and user names are
left out.

    python3 tests/make_page_fixtures.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import miquan_appium_scraper as base  # noqa: E402

PAGES = ["厄鸦之轮", "青楼2", "告白", "悲欢", "长安一片月", "花与爱丽丝", "逃脱艺术家"]


def is_tag_line(text: str) -> bool:
    parts = text.split()
    return len(parts) >= 2 and all(base.is_label_word(part) for part in parts)


def fixture_entries(entries: list[dict]) -> list[dict]:
    reviews = next(i for i, e in enumerate(entries) if e["text"] == "用户评价")
    # The copy starts with the title, right before its 剧情简介.
    copy_start = next(i for i, e in enumerate(entries) if i > reviews and e["text"] == "剧情简介") - 1
    copy_end = next(i for i, e in enumerate(entries) if i > copy_start and e["text"] == "剧本角色")
    synopsis = next(i for i, e in enumerate(entries) if e["text"] == "剧情简介")
    recommended = next(i for i, e in enumerate(entries) if e["text"] == "根据当前剧本推荐")
    keep = [
        e for i, e in enumerate(entries)
        if (i < reviews and not synopsis < i < recommended)   # not the synopsis, roles and creator's note
        or copy_start <= i <= copy_end
        or is_tag_line(e["text"]) and "活跃过" not in e["text"]
    ]
    return keep


def main() -> None:
    out = ROOT / "tests" / "fixtures"
    out.mkdir(parents=True, exist_ok=True)
    for query in PAGES:
        source = (ROOT / "logs" / "debug" / f"title_mismatch_{query}.xml").read_text(encoding="utf-8")
        entries = fixture_entries(base.text_entries(base.parse_xml(source)))
        (out / f"{query}.json").write_text(
            json.dumps({"query": query, "entries": entries}, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print(f"{query}: {len(entries)} entries")


if __name__ == "__main__":
    main()
