# Miquan Appium Scraper

Scrapers for collecting visible script ratings and review text from the iOS app `谜圈`.

## Project layout

- `data/sources/`: original source workbooks
- `data/search_terms/`: cleaned search input lists
- `data/ratings/`: scraper rating and review outputs
- `data/processed/`: merged analysis datasets
- `scripts/`: scraper, cleaning, and workbook-generation scripts
- `analysis/`: analysis notebooks
- `logs/`: Appium logs and debug snapshots
- `outputs/`: generated Excel deliverables

## Prerequisites

1. Keep Appium Server running on `http://127.0.0.1:4723`.
2. Keep the iPhone or iPad connected, trusted, unlocked, and awake.
3. Make sure `谜圈` is logged in.
4. Install Python dependencies:

```bash
python3 -m pip install -r requirements.txt
```

## Input

`data/search_terms/search_terms.csv` has been generated from:

`/Users/norazhan/Desktop/LARP/Text_Analysis/ocr/scripts/剧本杀合集目录-8月份已更新.xlsx`

The Huxiaoli source workbook is stored at `data/sources/狐小狸剧本杀.xlsx`. Regenerate its cleaned search lists with:

```bash
python3 scripts/process_huxiaoli_xlsx.py
```

The generated CSV files are written to `data/search_terms/`.

## iPad pipeline

Use the iPad scraper for the current ratings pipeline:

```bash
python3 scripts/miquan_ipad_appium_scraper.py --input data/search_terms/search_terms.csv --limit 3
```

Default outputs:

- `data/ratings/miquan_ipad_ratings.csv`
- `data/ratings/miquan_ipad_reviews.csv`
- `logs/debug_ipad/`

Common modes:

```bash
python3 scripts/miquan_ipad_appium_scraper.py --mode ratings
python3 scripts/miquan_ipad_appium_scraper.py --mode reviews
python3 scripts/miquan_ipad_appium_scraper.py --mode both
```

In ratings mode, the iPad scraper skips scripts that already have successful rows in:

`data/ratings/miquan_ratings.csv`

To ignore that skip list:

```bash
python3 scripts/miquan_ipad_appium_scraper.py --no-skip-iphone-ratings
```

To rerun items already present in the iPad output:

```bash
python3 scripts/miquan_ipad_appium_scraper.py --rerun-existing
```

## Corpus review run

Build the search list for the corpus books (852 titles; the 830 with text come first):

```bash
python3 scripts/build_corpus_search_terms.py --larp-data ~/LARP_corpus_data
```

Then test on a few scripts and check the output before the full run:

```bash
python3 scripts/miquan_ipad_appium_scraper.py --mode reviews --input data/search_terms/corpus_search_terms.csv --limit 3
```

Review runs write to `data/reviews/` (`miquan_ipad_reviews.csv` and `miquan_ipad_review_ratings.csv`, the ratings seen on the same day), never to the ratings-only files in `data/ratings/`, and they do not use the iPhone skip list. Each review row has a `scraped_at` date. A stopped run can simply be started again: scripts with saved reviews, or with zero reviews on Miquan, are skipped, and the rest are searched again. `--rerun-existing` starts from scratch.

## How a script page is read

The page header is read by position: the type tags and the player/duration line are the lines under the title, the dimension scores are the rows of the 维度评分 block, and the want/played/review counts are the first ones on the page. Each output row keeps all three dimensions as shown in `dimension_scores`, plus one column for each of the 15 dimensions players can choose from in the app.

While a script page is loading, some blocks are still blank and the dimensions shown can differ from those shown once it has loaded. The scraper therefore reads the page again, one second apart, until the header is complete (title, rating, three dimensions, player/duration line, want/played/review counts) and reads the same twice in a row, up to eight reads. This adds about two seconds per script; a page that never settles is kept as last read, with a notice in the log.

The rating files in `data/ratings/` were written before this was fixed (December 2026, tag `before-label-fix`). In them, dimensions outside an old 19-word list (治愈, 惊悚, 体验) are missing, tags are often missing or taken from a post card lower on the page, and some player/duration lines and want counts come from reviews or recommended scripts.

Check page reading without a device:

```bash
python3 -m unittest discover tests
```

`tests/fixtures/` holds the header of seven saved script pages (no reviews or user names); `tests/make_page_fixtures.py` rebuilds them from `logs/debug/`.

## Matching behavior

The iPad scraper uses relaxed title matching for common `谜圈` differences:

- punctuation-only differences, e.g. `怪谈事务所诡楼` vs `怪谈事务所：诡楼`
- full-width symbols, e.g. `Hi老妖婆` vs `Hi！老妖婆`
- parenthetical suffixes, e.g. `长生祭（cs祭）` vs `长生祭`
- Chinese/English reordered names, e.g. `往事ThePast` vs `ThePast往事`
- prefix titles, e.g. `猎人笔记雪夜` can match `猎人笔记：雪夜`

If exact search has no result, it can ask an AI model for better Chinese `剧本杀` search queries, then scans visible search results for the best matching title instead of blindly clicking the first row.

## AI fallback

Copy `.env.example` to `.env` and set your key:

```bash
cp .env.example .env
```

Supported variables:

- `MIQUAN_AI_API_KEY` or `OPENAI_API_KEY`
- `MIQUAN_AI_MODEL`, default `gpt-4o-mini`
- `MIQUAN_AI_API_URL`, default OpenAI chat completions URL

## iPad Appium config

Defaults are set for the current iPad:

- `00008112-0019593922DBA01E`
- `com.guozhan.WebDriverAgentRunner`

Override if needed:

```bash
python3 scripts/miquan_ipad_appium_scraper.py --udid YOUR_UDID --platform-version 26.3.1 --limit 3
```

You can also set `MIQUAN_IPAD_UDID`, `MIQUAN_IPAD_PLATFORM_VERSION`, `MIQUAN_IPAD_DEVICE_NAME`, `MIQUAN_IPAD_WDA_PORT`, and `MIQUAN_IPAD_WDA_BUNDLE_ID`.

## iPhone scraper

The original iPhone scraper is still available:

```bash
python3 scripts/miquan_appium_scraper.py --input data/search_terms/search_terms.csv --output data/ratings/miquan_reviews.csv
```

The scraper only reads text exposed through Appium from your logged-in app session. Keep scroll counts modest and respect the app's terms.
