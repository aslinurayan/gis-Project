"""English / Turkish texts of the app.

Every text on screen goes through ``t()``. The English text itself is the key,
so the code stays readable in English, and ``i18n_tr.TR`` holds the Turkish
version of each key. A key without a Turkish entry falls back to English, and
``tests/test_i18n.py`` checks that every key used in the app has one.

Widget values (page names, zoning types, value classes) stay in English inside
the code; only what is shown is translated, with ``format_func=t``.
Numbers follow the language: 12,345.6 in English and 12.345,6 in Turkish.
"""
from __future__ import annotations

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

from i18n_tr import TR

LANGS = {"en": "English", "tr": "Türkçe"}
DEFAULT_LANG = "en"


_last_lang = DEFAULT_LANG  # language of the last run; used only outside a run (Streamlit's test harness)


def lang() -> str:
    """The language chosen in the sidebar ("en" or "tr")."""
    global _last_lang
    if get_script_run_ctx() is None:
        return _last_lang
    value = st.session_state.get("lang")
    _last_lang = value if value in LANGS else DEFAULT_LANG
    return _last_lang


def is_tr() -> bool:
    return lang() == "tr"


def t(text: str, **values) -> str:
    """The text in the current language; ``{name}`` fields are filled from ``values``."""
    s = TR.get(text, text) if is_tr() else text
    return s.format(**values) if values else s


def upper(text: str) -> str:
    """Capital letters, with the Turkish dotted İ in Turkish ("Adil" -> "ADİL")."""
    if is_tr():
        text = text.replace("i", "İ").replace("ı", "I")
    return text.upper()


def num(value: float, decimals: int = 0, sign: bool = False) -> str:
    """A number with thousands separators in the style of the current language."""
    s = f"{value:{'+' if sign else ''},.{decimals}f}"
    if is_tr():
        s = s.replace(",", "\0").replace(".", ",").replace("\0", ".")
    return s


def pct(value: float, decimals: int = 0, sign: bool = False) -> str:
    """A percentage: "15 %" in English, "%15" in Turkish (the sign stays in front)."""
    n = num(value, decimals, sign)
    if not is_tr():
        return f"{n} %"
    return n[0] + "%" + n[1:] if n[:1] in "+-" else "%" + n


def tl(value: float) -> str:
    """An amount in Turkish lira."""
    return f"{num(value)} TL"


def language_switch(container) -> None:
    """The English / Türkçe switch at the top of the sidebar (English by default)."""
    if st.session_state.get("lang") not in LANGS:
        st.session_state["lang"] = st.session_state.get("_lang_last", DEFAULT_LANG)

    def keep_one():
        # A segmented control can be clicked off; keep the last language then.
        if st.session_state.get("lang") not in LANGS:
            st.session_state["lang"] = st.session_state.get("_lang_last", DEFAULT_LANG)
        st.session_state["_lang_last"] = st.session_state["lang"]

    container.segmented_control("Language / Dil", list(LANGS), format_func=LANGS.get, key="lang",
                                on_change=keep_one, label_visibility="collapsed")


def tr_message(message: str) -> str:
    """A validation message from src/ (always English there) in the chosen language."""
    if not is_tr():
        return message
    import re
    from i18n_tr import MESSAGE_PATTERNS
    for pattern, turkish in MESSAGE_PATTERNS:
        m = re.fullmatch(pattern, message, flags=re.S)
        if m:
            return turkish.format(*m.groups())
    return message
