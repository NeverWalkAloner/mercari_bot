from urllib.parse import urlencode

from mercari_bot.mercari_client import build_search_url, parse_products

SAMPLE_HTML = """
<html><body>
<div>
  <!-- title comes from the flat anchor text, price stripped out -->
  <a href="/item/m11111111">Sample Book One ¥2,500</a>

  <!-- title lives only in <img alt>, anchor text is just the price -->
  <a href="/item/m22222222">
    <img alt="Sample Book Two" />
    <span>US$5.28</span>
  </a>

  <!-- duplicate item id: second occurrence must be ignored -->
  <a href="/item/m11111111">Duplicate ¥9,999</a>

  <!-- no price at all: must be skipped -->
  <a href="/item/m33333333">No Price Here</a>

  <!-- condition label present in the card text -->
  <a href="/item/m44444444">目立った傷や汚れなし 中古の何か ¥800</a>

  <!-- not an item link at all: must be ignored -->
  <a href="/help/faq">Help</a>
</div>
</body></html>
"""


def test_build_search_url_encodes_keyword():
    expected = f"https://jp.mercari.com/search?{urlencode({'keyword': '本'})}"
    assert build_search_url("本", "https://jp.mercari.com/search") == expected


def test_parse_products_extracts_name_price_and_url_from_anchor_text():
    products = parse_products(SAMPLE_HTML)
    by_id = {p.url.rsplit("/", 1)[-1]: p for p in products}

    item = by_id["m11111111"]
    assert item.name == "Sample Book One"
    assert item.price == 2500.0
    assert item.url == "https://jp.mercari.com/item/m11111111"


def test_parse_products_falls_back_to_img_alt_and_strips_currency_code_prefix():
    products = parse_products(SAMPLE_HTML)
    by_id = {p.url.rsplit("/", 1)[-1]: p for p in products}

    item = by_id["m22222222"]
    assert item.name == "Sample Book Two"
    assert item.price == 5.28


def test_parse_products_deduplicates_by_item_id():
    products = parse_products(SAMPLE_HTML)
    ids = [p.url.rsplit("/", 1)[-1] for p in products]
    assert ids.count("m11111111") == 1


def test_parse_products_skips_anchors_without_a_price():
    products = parse_products(SAMPLE_HTML)
    ids = {p.url.rsplit("/", 1)[-1] for p in products}
    assert "m33333333" not in ids


def test_parse_products_ignores_non_item_links():
    products = parse_products(SAMPLE_HTML)
    assert all("/item/m" in p.url for p in products)


def test_parse_products_detects_condition_label():
    products = parse_products(SAMPLE_HTML)
    by_id = {p.url.rsplit("/", 1)[-1]: p for p in products}

    item = by_id["m44444444"]
    assert item.condition == "目立った傷や汚れなし"
    assert item.price == 800.0


def test_parse_products_defaults_condition_to_unknown():
    products = parse_products(SAMPLE_HTML)
    by_id = {p.url.rsplit("/", 1)[-1]: p for p in products}
    assert by_id["m11111111"].condition == "Unknown"


def test_parse_products_returns_empty_list_for_no_matches():
    assert parse_products("<html><body>no items here</body></html>") == []
