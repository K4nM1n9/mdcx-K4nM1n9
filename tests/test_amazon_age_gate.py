import pytest

import mdcx.core.amazon as amazon_module
from mdcx.core.amazon import _get_amazon_detail_html_with_age_gate, _is_amazon_age_warning_page

DETAIL_URL = "https://www.amazon.co.jp/dp/B012345678"
AGE_GATE_URL = (
    "https://www.amazon.co.jp/black-curtain/save-eligibility/black-curtain?returnUrl=/dp/B012345678&ref=nb_sb_noss"
)


@pytest.mark.parametrize(
    ("html_content", "expected"),
    [
        ("<html>警告:アダルトコンテンツ</html>", True),
        ("<html>警告：アダルトコンテンツ</html>", True),
        ('<html><div>アダルトコンテンツ</div><img id="landingImage"></html>', False),
        ("<html><div>アダルトコンテンツ</div><img id='landingImage'></html>", False),
        ("<html><div>通常の商品ページ</div></html>", False),
        ("", False),
    ],
)
def test_is_amazon_age_warning_page(html_content: str, expected: bool):
    assert _is_amazon_age_warning_page(html_content) is expected


@pytest.mark.asyncio
async def test_amazon_detail_age_gate_retries_black_curtain(monkeypatch: pytest.MonkeyPatch):
    """详情页首次命中年龄确认页时改走 black-curtain 入口重试，并最终拿到真实详情。"""
    detail_html = '<html><body><span id="productTitle">商品标题</span></body></html>'
    calls: list[str] = []

    async def fake_get_amazon_data(url: str):
        calls.append(url)
        if "black-curtain" in url:
            return True, detail_html
        return True, "<html><body>警告:アダルトコンテンツ</body></html>"

    monkeypatch.setattr(amazon_module, "get_amazon_data", fake_get_amazon_data)

    success, html = await _get_amazon_detail_html_with_age_gate(DETAIL_URL)

    assert success is True
    assert html == detail_html
    assert calls == [DETAIL_URL, AGE_GATE_URL]
