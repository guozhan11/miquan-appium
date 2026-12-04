"""Check that script pages are read correctly, without a device.

Each fixture is a script page saved by the scraper (see make_page_fixtures.py).
The expected values were read off the pages by eye; 青楼 also matches a
screenshot of the app. The pages hold the traps that broke the old parser:
a dimension outside its word list (厄鸦之轮: 惊悚), tag lines its word list
rejected (花与爱莉丝, 逃脱艺术家, 厄鸦之轮), post cards with a tag line that ends
in the difficulty, recommended scripts' counts, and a repeated header.

    python3 -m unittest discover tests
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import miquan_appium_scraper as base  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"

# query: (title, tags, dimensions, overall, info line, want, played, reviews)
EXPECTED = {
    "厄鸦之轮": ("厄鸦之轮", "欧美 还原 惊悚 都市", "剧情:7.5; 惊悚:7.4; 还原:7.4", "7.9",
             "4男2女 5.0小时 进阶 2022.05发行", "16807", "13720", "578"),
    "青楼2": ("青楼", "古风 阵营 欢乐 都市", "剧情:7.4; 欢乐:8.1; 阵营:7.5", "8.0",
            "4男3女 4.0小时 新手 2020.04发行", "157060", "269022", "16168"),
    "告白": ("告白诗", "中式 情感 沉浸 校园", "剧情:5.7; 情感:5.9; 沉浸:5.8", "5.3",
           "3男3女 4.0小时 新手 2024.05发行", "38863", "35374", "1403"),
    "悲欢": ("悲欢", "现代 情感 沉浸 成长", "剧情:7.2; 情感:7.2; 沉浸:7.1", "7.4",
           "3男3女 5.0小时 新手 2022.11发行", "2855", "985", "104"),
    "长安一片月": ("长安一片月", "古风 情感 沉浸 历史", "剧情:7.1; 沉浸:6.8; 情感:6.3", "6.8",
              "3男3女 4.5小时 进阶 2022.06发行", "328", "914", "68"),
    "花与爱丽丝": ("花与爱莉丝", "日式 还原 悬疑 都市", "剧情:7.7; 悬疑:7.4; 推理:7.4", "8.1",
              "4男3女 4.5小时 进阶 2022.06发行", "33856", "63981", "4069"),
    "逃脱艺术家": ("逃脱艺术家2：叙弗涅密契", "欧美 推理 设定 其他", "剧情:7.9; 推理:8.6; 玩法:8.3", "8.8",
              "3男3女 10.0小时 进阶 2025.03发行", "39075", "24130", "3865"),
}


def load(query: str) -> list[dict]:
    return json.loads((FIXTURES / f"{query}.json").read_text(encoding="utf-8"))["entries"]


def read(query: str, entries: list[dict] | None = None) -> dict[str, str]:
    summary = base.parse_summary_entries(entries if entries is not None else load(query), query)
    return {**base.script_summary_dict(summary), "script_title": summary.script_title}


class SavedPages(unittest.TestCase):
    def test_every_field(self):
        for query, expected in EXPECTED.items():
            title, tags, dims, overall, info, want, played, reviews = expected
            with self.subTest(page=query):
                row = read(query)
                self.assertEqual(row["script_title"], title)
                self.assertEqual(row["tags"], tags)
                self.assertEqual(row["dimension_scores"], dims)
                self.assertEqual(row["overall_rating"], overall)
                self.assertEqual(row["metadata"], info)
                self.assertEqual((row["want_count"], row["played_count"], row["review_count"]), (want, played, reviews))

    def test_dimension_columns(self):
        row = read("厄鸦之轮")
        self.assertEqual((row["剧情"], row["惊悚"], row["还原"]), ("7.5", "7.4", "7.4"))
        self.assertEqual(sum(row[d] != "0" for d in base.DIMENSION_COLUMNS), 3)


class Traps(unittest.TestCase):
    def test_new_dimension_is_kept(self):
        entries = [dict(e, text="新维度") if e["text"] == "惊悚" else e for e in load("厄鸦之轮")]
        row = read("厄鸦之轮", entries)
        self.assertEqual(row["dimension_scores"], "剧情:7.5; 新维度:7.4; 还原:7.4")

    def test_no_tags_when_the_page_has_none(self):
        # Without its own tag line, the post cards' "欧美 还原 惊悚 进阶" must not be taken.
        entries = [e for e in load("厄鸦之轮") if e["text"] != "欧美 还原 惊悚 都市"]
        self.assertEqual(read("厄鸦之轮", entries)["tags"], "")

    def test_review_mentioning_players_and_hours(self):
        review = {"text": "4男3女 推荐反串 打了5小时", "x": 12, "y": 2227, "width": 406, "height": 152, "visible": False}
        self.assertEqual(read("青楼2", load("青楼2") + [review])["metadata"], "4男3女 4.0小时 新手 2020.04发行")

    def test_synopsis_heading_listed_before_the_score(self):
        # A shallow read (snapshotMaxDepth 13 on an iPad Air 3) lists 剧情简介 second;
        # the overall score must still come from its place on the page, not the 剧情 score.
        entries = load("厄鸦之轮")
        intro = [e for e in entries if e["text"] == "剧情简介"]
        overall = [e for e in entries if e["text"] == "7.9" and e["x"] <= 140]
        rest = [e for e in entries[1:] if e not in intro and e not in overall]
        reordered = entries[:1] + intro + rest + overall
        self.assertEqual(read("厄鸦之轮", reordered)["overall_rating"], "7.9")

    def test_score_block_higher_up(self):
        # Without a ranking badge or tag line the rating block sits higher (seen on 梵高先生,
        # with 谜圈评分 above y 240); the score is found under its label, not at a fixed height.
        entries = [e for e in load("厄鸦之轮") if e["text"] != "欧美 还原 惊悚 都市"]
        raised = [dict(e, y=e["y"] - 40) if 200 <= e["y"] <= 400 else e for e in entries]
        overall = [e for e in raised if e["text"] == "7.9" and e["x"] <= 140]
        rest = [e for e in raised if e not in overall]
        self.assertEqual(read("厄鸦之轮", rest + overall)["overall_rating"], "7.9")


class HalfLoadedPage(unittest.TestCase):
    """A page is read again until its header is complete and reads the same twice in a row."""

    EARLY = "情感:7.3; 沉浸:7.3; 演绎:7.3"
    LOADED = "剧情:7.2; 情感:7.3; 推理:6.3"

    def page(self, dimensions, **blank):
        fields = dict(query="涂川", script_title="涂川", overall_rating="7.3", dimension_scores=dimensions,
                      metadata="4男3女 4.5小时 进阶 2021.02发行", want_count="72830人想玩",
                      played_count="155589人玩过", review_count="4149人点评")
        return base.ScriptSummary(**{**fields, **blank})

    def reads(self, *pages, max_reads=4):
        pages = iter(pages)
        pauses = []
        summary = base.read_settled_summary(lambda: next(pages), pause=pauses.append, max_reads=max_reads)
        return summary, len(pauses)

    def test_saved_pages_are_complete(self):
        for query in EXPECTED:
            with self.subTest(page=query):
                self.assertTrue(base.header_is_complete(base.parse_summary_entries(load(query), query)))

    def test_page_with_a_blank_block_is_not_complete(self):
        entries = [e for e in load("青楼2") if "人点评" not in e["text"]]
        self.assertFalse(base.header_is_complete(base.parse_summary_entries(entries, "青楼2")))

    def test_waits_for_the_loaded_dimensions(self):
        summary, pauses = self.reads(self.page(self.EARLY), self.page(self.LOADED), self.page(self.LOADED))
        self.assertEqual((summary.dimension_scores, pauses), (self.LOADED, 2))

    def test_same_but_incomplete_twice_is_not_enough(self):
        half = self.page(self.EARLY, review_count="")
        summary, _ = self.reads(half, half, self.page(self.LOADED), self.page(self.LOADED))
        self.assertEqual(summary.dimension_scores, self.LOADED)

    def test_settled_page_costs_one_extra_read(self):
        self.assertEqual(self.reads(self.page(self.LOADED), self.page(self.LOADED))[1], 1)

    def test_gives_up_and_keeps_the_last_read(self):
        pages = [self.page(self.LOADED, overall_rating=str(i)) for i in range(4)]
        summary, pauses = self.reads(*pages)
        self.assertEqual((summary.overall_rating, pauses), ("3", 3))

    def test_no_title_is_not_read_again(self):
        self.assertEqual(self.reads(self.page("", script_title=""))[1], 0)


class OutputFiles(unittest.TestCase):
    def test_round_trip(self):
        row = read("厄鸦之轮")
        again = base.script_summary_dict(base.rating_row_to_summary(row))
        self.assertEqual(again["dimension_scores"], row["dimension_scores"])
        self.assertEqual(again["惊悚"], "7.4")

    def test_file_written_before_the_fix(self):
        old_row = {"query": "绣春刀", "script_title": "绣春刀", "overall_rating": "7.1", "剧情": "7.1",
                   "情感": "7.1", "机制": "6.9", "故事": "0", "tags": "古风 机制 沉浸 武侠"}
        summary = base.rating_row_to_summary(old_row)
        self.assertEqual(summary.dimension_scores, "剧情:7.1; 情感:7.1; 机制:6.9")

    def test_review_dimensions_include_all_fifteen(self):
        # Review cells read without positions list the score before its dimension.
        pairs = base.extract_score_pairs(["9", "剧情", "8", "惊悚", "7", "体验", "6", "治愈"])
        self.assertEqual(pairs, [("剧情", "9"), ("惊悚", "8"), ("体验", "7"), ("治愈", "6")])


if __name__ == "__main__":
    unittest.main()
