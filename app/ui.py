"""Visual building blocks of the app: page style, header band, cards and notes.

The look is the app's own "lake and steppe" style (see .streamlit/config.toml):
a deep green-blue for the brand and actions, a warm wheat accent, white cards
on a soft paper background. All styling is plain CSS inside this module, so
no font, icon or style sheet is loaded from the internet.
"""
from __future__ import annotations

from html import escape

import streamlit as st

from i18n import t, upper

BRAND = "#11635c"
BRAND_DARK = "#0c4a45"
ACCENT = "#d9952b"
INK = "#1d2b2a"
MUTED = "#5b6b68"
LINE = "#d3ddd8"

# Height of the maps, so that every page uses the same sizes.
MAP_HEIGHT = 540
MAP_HEIGHT_SMALL = 400

TONES = {
    "brand": BRAND,
    "accent": ACCENT,
    "good": "#1a9850",
    "fair": "#4575b4",
    "bad": "#d73027",
    "muted": "#8a9a96",
}

CSS = f"""
<style>
/* page width and spacing */
.block-container {{ padding-top: 3.8rem; padding-bottom: 2.5rem; max-width: 1380px; }}
h1, h2, h3 {{ color: {INK}; letter-spacing: -0.01em; }}

/* header band */
.lv-hero {{ margin: 0 0 10px; background: linear-gradient(120deg, {BRAND_DARK} 0%, {BRAND} 62%, #2f8a78 100%);
  color: #fff; border-radius: 16px; padding: 18px 24px 16px;
  box-shadow: 0 6px 18px rgba(12, 74, 69, 0.18); position: relative; overflow: hidden; }}
.lv-hero:after {{ content: ""; position: absolute; right: -60px; bottom: -80px; width: 260px; height: 260px;
  border-radius: 50%; border: 28px solid rgba(217, 149, 43, 0.28); }}
.lv-hero .lv-kicker {{ font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.12em; opacity: 0.85; }}
.lv-hero .lv-title {{ font-size: 1.55rem; font-weight: 750; line-height: 1.25; margin: 4px 0 10px; max-width: 900px; }}
.lv-hero .lv-chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; position: relative; z-index: 1; }}
.lv-chip {{ background: rgba(255, 255, 255, 0.14); border: 1px solid rgba(255, 255, 255, 0.28);
  border-radius: 999px; padding: 2px 11px; font-size: 0.82rem; }}
.lv-hero .lv-people {{ font-size: 0.9rem; line-height: 1.55; position: relative; z-index: 1; }}
.lv-hero .lv-people b {{ color: #ffe2ad; font-weight: 650; }}

/* page title and intro */
.lv-pagehead {{ display: flex; align-items: baseline; gap: 12px; margin: 14px 0 2px; }}
.lv-pagehead .lv-num {{ background: {ACCENT}; color: #fff; font-weight: 700; border-radius: 8px;
  padding: 1px 9px; font-size: 0.9rem; }}
.lv-pagehead .lv-h {{ font-size: 1.5rem; font-weight: 720; color: {INK}; }}
.lv-intro {{ margin: 6px 0 14px; background: #fff; border: 1px solid {LINE}; border-radius: 14px; padding: 14px 18px; }}
.lv-intro .lv-what {{ font-size: 1.0rem; color: {INK}; margin-bottom: 8px; }}
.lv-steps {{ display: flex; flex-wrap: wrap; gap: 8px; }}
.lv-step {{ box-sizing: border-box; min-width: 0; flex: 1 1 210px; background: #f3f7f5; border-radius: 10px; padding: 8px 10px;
  font-size: 0.88rem; color: {INK}; display: flex; gap: 8px; align-items: flex-start; }}
.lv-step span {{ background: {BRAND}; color: #fff; border-radius: 50%; min-width: 22px; height: 22px;
  display: inline-flex; align-items: center; justify-content: center; font-size: 0.78rem; font-weight: 700; }}

/* section headings */
.lv-section {{ font-weight: 700; font-size: 1.05rem; color: {INK}; margin: 8px 0 2px;
  border-left: 4px solid {ACCENT}; padding-left: 9px; }}

/* result cards */
.lv-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 190px), 1fr));
  gap: 12px; margin: 6px 0 14px; }}
.lv-card {{ box-sizing: border-box; min-width: 0; margin: 0; background: #fff; border: 1px solid {LINE};
  border-top: 4px solid var(--tone); border-radius: 12px; padding: 10px 14px 12px;
  box-shadow: 0 1px 3px rgba(29, 43, 42, 0.06); overflow-wrap: anywhere; }}
.lv-card .lv-k {{ font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.06em; color: {MUTED}; }}
.lv-card .lv-v {{ font-size: 1.3rem; font-weight: 750; color: {INK}; line-height: 1.3; margin: 2px 0; }}
.lv-card .lv-s {{ font-size: 0.82rem; color: {MUTED}; line-height: 1.35; }}

/* st.metric looks like a card everywhere */
div[data-testid="stMetric"] {{ background: #fff; border: 1px solid {LINE}; border-radius: 12px;
  padding: 10px 14px; box-shadow: 0 1px 3px rgba(29, 43, 42, 0.06); }}
div[data-testid="stMetricLabel"] p {{ font-size: 0.8rem; color: {MUTED}; }}
div[data-testid="stMetricValue"] {{ font-size: 1.35rem; white-space: normal; overflow-wrap: anywhere; }}
div[data-testid="stMetricValue"] > div {{ white-space: normal; overflow: visible; text-overflow: clip; }}

/* verdict banner (fair-price check) */
.lv-verdict {{ margin: 6px 0 12px; border-radius: 14px; padding: 14px 18px; color: #fff; background: var(--tone);
  display: flex; flex-wrap: wrap; align-items: center; gap: 6px 18px; }}
.lv-verdict .lv-label {{ font-size: 1.7rem; font-weight: 800; letter-spacing: 0.04em; }}
.lv-verdict .lv-band {{ font-size: 0.95rem; opacity: 0.95; }}

/* plain-language explanation under a result */
.lv-explain {{ background: #eef5f2; border-left: 4px solid {BRAND}; border-radius: 10px;
  padding: 10px 14px; margin: 8px 0 12px; color: {INK}; }}

/* empty state (before the user clicks) */
.lv-empty {{ margin: 6px 0 14px; background: #fff; border: 1.5px dashed {LINE}; border-radius: 14px; padding: 22px 18px;
  text-align: center; color: {MUTED}; }}
.lv-empty b {{ color: {INK}; font-size: 1.05rem; }}

/* maps: rounded frame, same look on every page */
iframe[title*="streamlit_folium"] {{ border-radius: 14px; border: 1px solid {LINE};
  box-shadow: 0 2px 8px rgba(29, 43, 42, 0.08); }}

/* tabs */
button[data-baseweb="tab"] p {{ font-weight: 600; }}

/* sidebar: readable navigation menu */
section[data-testid="stSidebar"] .lv-side-brand {{ font-weight: 800; color: {BRAND_DARK}; font-size: 1.25rem;
  line-height: 1.2; margin-top: -0.6rem; }}
section[data-testid="stSidebar"] .lv-side-title {{ font-size: 0.85rem; color: {INK}; line-height: 1.4; margin: 4px 0 10px; }}
section[data-testid="stSidebar"] .lv-side-team {{ background: #fff; border: 1px solid {LINE}; border-radius: 12px;
  padding: 9px 12px; font-size: 0.85rem; line-height: 1.55; color: {INK}; }}
section[data-testid="stSidebar"] .lv-side-team .lv-role {{ font-size: 0.72rem; text-transform: uppercase;
  letter-spacing: 0.08em; color: {MUTED}; margin-top: 4px; }}
section[data-testid="stSidebar"] .lv-side-label {{ font-size: 0.72rem; font-weight: 700; text-transform: uppercase;
  letter-spacing: 0.1em; color: {MUTED}; margin: 14px 0 2px 6px; }}
section[data-testid="stSidebar"] div[role="radiogroup"] {{ gap: 4px; width: 100%; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label {{ width: 100%; margin: 0;
  padding: 10px 14px; border-radius: 12px; cursor: pointer; transition: background 0.15s ease; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {{ display: none; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label p {{ font-size: 1.0rem; font-weight: 650;
  color: {INK}; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{ background: rgba(17, 99, 92, 0.09); }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{
  background: linear-gradient(120deg, {BRAND} 0%, {BRAND_DARK} 100%);
  box-shadow: 0 4px 12px rgba(12, 74, 69, 0.25); }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p,
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) span {{ color: #fff; }}
section[data-testid="stSidebar"] .lv-side-model {{ background: #fff; border: 1px solid {LINE}; border-radius: 12px;
  padding: 9px 12px; font-size: 0.85rem; line-height: 1.6; color: {INK}; }}
section[data-testid="stSidebar"] hr {{ margin: 14px 0 6px; }}

/* footer */
.lv-footer {{ margin-top: 18px; border-top: 1px solid {LINE}; padding-top: 12px; font-size: 0.8rem; color: {MUTED}; }}
.lv-footer .lv-warn {{ background: #fbf3e4; border: 1px solid #efd9b0; color: #6b4b12; border-radius: 10px;
  padding: 8px 12px; margin-bottom: 8px; font-size: 0.85rem; }}
</style>
"""


def apply_style():
    """Add the app's style sheet to the page (call once per run)."""
    if hasattr(st, "html"):
        st.html(CSS)
    else:
        st.markdown(CSS, unsafe_allow_html=True)


def hero(kicker: str, title: str, chips: list[str], people_html: str):
    """The header band at the top of every page."""
    chip_html = "".join(f"<span class='lv-chip'>{escape(c)}</span>" for c in chips)
    st.markdown(
        f"<div class='lv-hero'><div class='lv-kicker'>{escape(kicker)}</div>"
        f"<div class='lv-title'>{escape(title)}</div>"
        f"<div class='lv-chips'>{chip_html}</div>"
        f"<div class='lv-people'>{people_html}</div></div>",
        unsafe_allow_html=True,
    )


def page_head(number: int, title: str, what: str, steps: list[str] | None = None):
    """Page number and title, then a card that says what the page does and how to use it."""
    st.markdown(f"<div class='lv-pagehead'><span class='lv-num'>{number}</span>"
                f"<span class='lv-h'>{escape(title)}</span></div>", unsafe_allow_html=True)
    body = f"<div class='lv-what'><b>{escape(t('What this page does:'))}</b> {escape(what)}</div>"
    if steps:
        body += "<div class='lv-steps'>" + "".join(
            f"<div class='lv-step'><span>{i}</span><div>{escape(t)}</div></div>"
            for i, t in enumerate(steps, 1)) + "</div>"
    st.markdown(f"<div class='lv-intro'>{body}</div>", unsafe_allow_html=True)


def section(title: str):
    """A small heading inside a page."""
    st.markdown(f"<div class='lv-section'>{escape(title)}</div>", unsafe_allow_html=True)


def card_html(label: str, value: str, sub: str = "", tone: str = "brand") -> str:
    color = TONES.get(tone, tone)
    sub_html = f"<div class='lv-s'>{sub}</div>" if sub else ""
    return (f"<div class='lv-card' style='--tone:{color};box-sizing:border-box;min-width:0;"
            f"border-top:4px solid {color}'><div class='lv-k'>{escape(label)}</div>"
            f"<div class='lv-v'>{escape(value)}</div>{sub_html}</div>")


def cards(items: list[tuple]):
    """A row of result cards. Each item is (label, value[, sub[, tone]])."""
    st.markdown("<div class='lv-grid' style='display:grid;gap:12px;margin:6px 0 14px;"
                "grid-template-columns:repeat(auto-fill,minmax(min(100%,190px),1fr))'>"
                + "".join(card_html(*it) for it in items) + "</div>",
                unsafe_allow_html=True)


def verdict(label: str, color: str, band_text: str):
    """The coloured verdict banner of the fair-price check."""
    st.markdown(f"<div class='lv-verdict' style='--tone:{color}'><span class='lv-label'>{escape(upper(label))}</span>"
                f"<span class='lv-band'>{escape(band_text)}</span></div>", unsafe_allow_html=True)


def explain(text: str):
    """A plain-language sentence that explains the result shown above it (may hold <b> tags)."""
    st.markdown(f"<div class='lv-explain'>{text}</div>", unsafe_allow_html=True)


def empty_state(title: str, text: str):
    """What a result panel shows before the user has chosen anything."""
    st.markdown(f"<div class='lv-empty'><b>{escape(title)}</b><br>{escape(text)}</div>", unsafe_allow_html=True)
