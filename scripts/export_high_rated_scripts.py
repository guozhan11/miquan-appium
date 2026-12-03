#!/usr/bin/env python3
"""Export unique Miquan scripts whose overall rating meets a cutoff."""

from __future__ import annotations

import argparse
import csv
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DEFAULT_INPUT_DIR = PROJECT_DIR / "data" / "ratings"
DEFAULT_OUTPUT = (
    PROJECT_DIR
    / "outputs"
    / "high-rated-scripts-20260921"
    / "谜圈8.0分及以上剧本及类型.xlsx"
)
SOURCE_FILE_ORDER = (
    "miquan_ipad_ratings.csv",
    "huxiaoli_ipad_ratings.csv",
    "miquan_ratings.csv",
)

TYPE_KEYWORDS = {
    "中式", "日式", "欧美", "港澳", "国外", "古风", "民国", "现代", "都市",
    "校园", "乡土", "宫廷", "豪门", "历史", "未来", "末日", "架空", "虚构",
    "推理", "硬核", "本格", "还原", "悬疑", "刑侦", "设定", "机制", "博弈",
    "阵营", "跑团", "食玩", "情感", "沉浸", "欢乐", "惊悚", "怪谈", "演绎",
    "演绎法", "新手", "进阶", "其他", "家国", "成长", "治愈", "立意", "思辨",
    "战争", "权谋", "武侠", "仙侠", "玄幻", "神话", "童话", "二次元", "科幻",
    "穿越", "魔法", "动物", "拟人",
}


@dataclass
class ScriptRating:
    title: str
    overall_rating: float
    tags: str
    played_count: float
    review_count: float
    source_modified_at: datetime


def parse_rating(value: object) -> float | None:
    """Return a numeric rating, or None when the field is empty or invalid."""
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def clean_type_tags(value: object) -> str:
    """Keep normal tags unchanged and extract four type words from noisy review text."""
    text = "" if value is None else re.sub(r"\s+", " ", str(value)).strip()
    marker = re.search(r"(?:剧本)?类型\s*[:：]\s*|适合人群\s*[:：]\s*", text)
    if not marker:
        return text

    type_text = re.split(
        r"剧评\s*[:：]?|剧情感受\s*[:：]?|难易程|全文|[❤🙀]",
        text[marker.end() :],
        maxsplit=1,
    )[0]
    tokens = [
        token.strip("，,。.;；：:（）()【】[]")
        for token in re.split(r"[\s/|｜、，,]+", type_text)
        if token.strip("，,。.;；：:（）()【】[]")
    ]
    extracted = [token for token in tokens if token in TYPE_KEYWORDS][:4]
    return " ".join(extracted) if extracted else text


def load_high_rated_scripts(input_dir: Path, cutoff: float) -> list[ScriptRating]:
    """Load qualifying Miquan ratings and deduplicate them by displayed title."""
    records: dict[str, ScriptRating] = {}

    for filename in SOURCE_FILE_ORDER:
        source_path = input_dir / filename
        if not source_path.exists():
            continue
        source_modified_at = datetime.fromtimestamp(source_path.stat().st_mtime).astimezone()

        with source_path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                title = (row.get("script_title") or "").strip()
                rating = parse_rating(row.get("overall_rating"))
                tags = clean_type_tags(row.get("tags"))
                played_count = parse_rating(row.get("played_count")) or 0
                review_count = parse_rating(row.get("review_count")) or 0

                if not title or rating is None or rating < cutoff:
                    continue
                if review_count == 0:
                    continue

                existing = records.get(title)
                if existing is None:
                    records[title] = ScriptRating(
                        title,
                        rating,
                        tags,
                        played_count,
                        review_count,
                        source_modified_at,
                    )
                elif not existing.tags and tags:
                    # Duplicate searches can reach the same Miquan title. Preserve
                    # the available type label without creating another output row.
                    existing.tags = tags

    return sorted(records.values(), key=lambda item: (-item.overall_rating, item.title.casefold()))


def write_workbook(output_path: Path, scripts: list[ScriptRating], cutoff: float) -> None:
    """Write a basic Excel workbook containing the filtered scripts."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = f"{cutoff:.1f}分及以上剧本"
    sheet.sheet_view.showGridLines = True

    sheet.merge_cells("A1:F1")
    sheet["A1"] = "谜圈高评分剧本及类型"
    sheet["A1"].font = Font(name="Arial", size=14, bold=True)
    sheet["A1"].alignment = Alignment(horizontal="left", vertical="center")
    sheet.row_dimensions[1].height = 24

    sheet.merge_cells("A2:F2")
    sheet["A2"] = (
        f"筛选条件：谜圈总评分 ≥ {cutoff:.1f}；点评数 > 0；按谜圈剧本名称去重。"
        "“未抓取到类型标签”表示源数据没有可用标签。"
    )
    sheet["A2"].font = Font(name="Arial", size=10, italic=True)
    sheet["A2"].alignment = Alignment(horizontal="left", vertical="center")

    sheet.merge_cells("A3:F3")
    sheet["A3"] = (
        "评分数据抓取于2026年6月17日，不代表谜圈当前实时评分，现有评分可能已有变化。"
    )
    sheet["A3"].font = Font(name="Arial", size=10, italic=True)
    sheet["A3"].alignment = Alignment(horizontal="left", vertical="center")

    headers = ["序号", "剧本名称", "谜圈总评分", "玩过人数", "点评数", "类型"]
    sheet.append(headers)

    for index, item in enumerate(scripts, start=1):
        sheet.append(
            [
                index,
                item.title,
                item.overall_rating,
                int(item.played_count) if item.played_count.is_integer() else item.played_count,
                int(item.review_count) if item.review_count.is_integer() else item.review_count,
                item.tags or "未抓取到类型标签",
            ]
        )

    last_row = 4 + len(scripts)
    for cell in sheet[4]:
        cell.font = Font(name="Arial", size=10, bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
    sheet.row_dimensions[4].height = 20

    for row in sheet.iter_rows(min_row=5, max_row=last_row, min_col=1, max_col=6):
        for cell in row:
            cell.font = Font(name="Arial", size=10)
            cell.alignment = Alignment(vertical="center")
        row[0].alignment = Alignment(horizontal="center", vertical="center")
        row[2].alignment = Alignment(horizontal="right", vertical="center")
        row[2].number_format = "0.0"
        row[3].alignment = Alignment(horizontal="right", vertical="center")
        row[3].number_format = "#,##0"
        row[4].alignment = Alignment(horizontal="right", vertical="center")
        row[4].number_format = "#,##0"

    sheet.column_dimensions["A"].width = 8
    sheet.column_dimensions["B"].width = 34
    sheet.column_dimensions["C"].width = 13
    sheet.column_dimensions["D"].width = 14
    sheet.column_dimensions["E"].width = 12
    sheet.column_dimensions["F"].width = 55
    sheet.freeze_panes = "B5"
    sheet.auto_filter.ref = f"A4:F{last_row}"
    sheet.print_title_rows = "4:4"
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    sheet.page_margins.left = 0.3
    sheet.page_margins.right = 0.3

    workbook.save(output_path)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "筛选谜圈总评分达到指定分数且点评数大于 0 的剧本，"
            "按剧本名称去重并导出类型标签。"
        )
    )
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--cutoff", type=float, default=8.0)
    args = parser.parse_args()

    scripts = load_high_rated_scripts(args.input_dir, args.cutoff)
    write_workbook(args.output, scripts, args.cutoff)

    tagged_count = sum(bool(item.tags) for item in scripts)
    print(f"输出文件：{args.output}")
    print(f"剧本数量：{len(scripts)}")
    print(f"有类型标签：{tagged_count}")
    print(f"无类型标签：{len(scripts) - tagged_count}")


if __name__ == "__main__":
    main()
