"""
Tests of the English / Turkish texts of the web app (run with `pytest -q`).

Every text the app passes to t() must have a Turkish version with the same
{placeholders}; numbers must follow the Turkish style; and every page must
open in both languages.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
sys.path[:0] = [str(ROOT), str(APP)]

import i18n  # noqa: E402
from i18n_tr import MESSAGE_PATTERNS, TR  # noqa: E402

PAGES = ["Map & valuation", "Fair-price check", "Search listings", "Scenarios", "Price index map",
         "Upload data & update model", "Model performance", "Downloads", "About & data sources"]


def _literal(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _literal(node.left), _literal(node.right)
        if a is not None and b is not None:
            return a + b
    return None


def _keys_in_code() -> set[str]:
    keys = set()
    for f in ("streamlit_app.py", "maps.py", "ui.py"):
        for n in ast.walk(ast.parse((APP / f).read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "t" and n.args:
                v = _literal(n.args[0])
                if v is not None:
                    keys.add(v)
    return keys


def _fields(s: str) -> set[str]:
    return set(re.findall(r"\{(\w+)\}", s))


def test_every_text_in_the_code_has_a_turkish_version():
    missing = sorted(k for k in _keys_in_code() if k not in TR)
    assert not missing, missing


def test_values_shown_with_t_have_turkish_versions():
    from src import config as C
    from src.value_map import INDEX_LABELS
    import maps as M
    words = [C.PROJECT_TITLE, C.STUDY_AREA_NAME, C.DISCLAIMER, *PAGES, *INDEX_LABELS, *M.BASEMAPS,
             "Underpriced", "Fair", "Overpriced"]
    for values in C.CATEGORICAL_FEATURES.values():
        words += values
    missing = [w for w in words if w not in TR]
    assert not missing, missing


def test_turkish_texts_keep_the_placeholders():
    wrong = [k for k, v in TR.items() if _fields(k) != _fields(v) or not v.strip()]
    assert not wrong, wrong


def test_numbers_follow_the_language(monkeypatch):
    monkeypatch.setattr(i18n, "lang", lambda: "en")
    assert i18n.num(1234567.891, 1) == "1,234,567.9"
    assert i18n.pct(15) == "15 %"
    monkeypatch.setattr(i18n, "lang", lambda: "tr")
    assert i18n.num(1234567.891, 1) == "1.234.567,9"
    assert i18n.pct(15) == "%15"
    assert i18n.pct(-4.2, 1, sign=True) == "-%4,2"
    assert i18n.tl(2500000) == "2.500.000 TL"
    assert i18n.t("Fair") == "Adil"
    assert i18n.t("Not a key") == "Not a key"


def test_upload_messages_are_translated(monkeypatch):
    monkeypatch.setattr(i18n, "lang", lambda: "tr")
    assert i18n.tr_message("3 duplicate row(s) were removed.") == "3 yinelenen satır silindi."
    assert i18n.tr_message("Point is outside the study area (rows 2, 5)") == \
        "Nokta çalışma alanının dışında (satırlar 2, 5)"
    for pattern, turkish in MESSAGE_PATTERNS:
        assert re.compile(pattern).groups == len(re.findall(r"\{\d+\}", turkish)), pattern


@pytest.mark.parametrize("lang", ["en", "tr"])
def test_every_page_opens_in_both_languages(lang):
    pytest.importorskip("streamlit.testing.v1")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=600)
    at.session_state["lang"] = lang
    at.run()
    for page in PAGES:
        at.sidebar.radio[0].set_value(page)
        at.run()
        assert not at.exception, (page, [e.value for e in at.exception])
        heads = [m.value for m in at.markdown if "lv-pagehead" in m.value]
        assert len(heads) == 1, page
    if lang == "tr":
        assert any("Danışman" in m.value for m in at.markdown)


def test_turkish_capitals(monkeypatch):
    monkeypatch.setattr(i18n, "lang", lambda: "tr")
    assert i18n.upper("Adil") == "ADİL"
    assert i18n.upper("Pahalı") == "PAHALI"
    monkeypatch.setattr(i18n, "lang", lambda: "en")
    assert i18n.upper("Fair") == "FAIR"
