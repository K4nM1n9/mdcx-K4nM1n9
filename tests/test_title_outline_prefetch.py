from copy import deepcopy
from types import SimpleNamespace

import pytest

from mdcx.core import file_crawler
from mdcx.core import translate as core_translate
from mdcx.core import utils as core_utils
from mdcx.models.types import CrawlersResult, CrawlTask


def _setup_prefetch(monkeypatch, translated_title="提前翻译的标题", translated_outline="提前翻译的简介"):
    # The production guard only disables background work during automatic test runs.
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    fake_config = SimpleNamespace(
        translate_config=SimpleNamespace(translate_by=["llm"]),
        main_mode=1,
    )
    monkeypatch.setattr(file_crawler, "manager", SimpleNamespace(config=fake_config))
    # These tests isolate the normalization boundary; the full deals are covered elsewhere.
    monkeypatch.setattr(core_utils, "deal_some_field", lambda _snapshot: None)
    monkeypatch.setattr(core_utils, "replace_special_word", lambda _snapshot: None)
    seen = []

    async def fake_translate(snapshot, cd_part, movie_number):
        seen.append((snapshot.title, snapshot.outline, cd_part, movie_number))
        snapshot.title = translated_title
        snapshot.outline = translated_outline
        snapshot.outline_from = "llm"

    monkeypatch.setattr(core_translate, "translate_title_outline", fake_translate)
    task_input = CrawlTask.empty()
    task_input.number = "ABP-966"
    return seen, task_input


@pytest.mark.asyncio
async def test_prefetch_uses_same_normalization_as_crawler_result(monkeypatch):
    seen, task_input = _setup_prefetch(monkeypatch)
    raw = CrawlersResult.empty()
    raw.title = "原始...标题"
    raw.outline = "简介・内容"
    raw.number = "ABP-966"
    scraper = file_crawler.FileScraper(config=None, crawler_provider=None)

    scraper._start_title_outline_prefetch(raw, task_input)
    assert raw.title == "原始...标题"  # The live crawler result is not mutated by speculative work.

    # FileScraper.run applies this normalization after _crawl returns to the real scraper.
    live = file_crawler._deal_res(raw)
    assert live.title == "原始…标题"
    assert live.outline == "简介·内容"

    adopted = await scraper.consume_title_outline_prefetch(live, "", "ABP-966")

    assert adopted is True
    assert seen == [("原始…标题", "简介·内容", "", "ABP-966")]
    assert live.title == "提前翻译的标题"
    assert live.outline == "提前翻译的简介"
    assert live.outline_from == "llm"


@pytest.mark.asyncio
async def test_prefetch_is_rejected_if_final_source_changes(monkeypatch):
    seen, task_input = _setup_prefetch(monkeypatch)
    raw = CrawlersResult.empty()
    raw.title = "原始标题"
    raw.outline = "原始简介"
    raw.number = "ABP-966"
    scraper = file_crawler.FileScraper(config=None, crawler_provider=None)

    scraper._start_title_outline_prefetch(raw, task_input)
    live = deepcopy(raw)
    live.title = "后续来源修正的标题"

    adopted = await scraper.consume_title_outline_prefetch(live, "", "ABP-966")

    assert adopted is False
    assert len(seen) == 1
    assert live.title == "后续来源修正的标题"
    assert live.outline == "原始简介"
    assert live.outline_from == ""
