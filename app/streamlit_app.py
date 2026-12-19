"""
Land Parcel Valuation – web GIS decision-support application (Streamlit).

Run locally:
    streamlit run app/streamlit_app.py

Every page shows the project title, the group members and the supervisor,
and a note that the results are guidance only.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import common as S
import maps as M
from src import config as C
from src import registry
from src.data_io import dataset_paths, read_uploaded_table, validate_listings
from src.features_local import apply_facility_table, scenario_columns, with_new_facility
from src.update_model import before_after_table, retrain
from src.value_map import INDEX_LABELS, index_class, predict_grid

st.set_page_config(page_title="Land Parcel Valuation | CME434", page_icon="🗺️", layout="wide")

PAGES = [
    "Map & valuation",
    "Fair-price check",
    "Search listings",
    "Scenarios",
    "Price index map",
    "Upload data & update model",
    "Model performance",
    "Downloads",
    "About & data sources",
]

# Plain-language explanations of the terms used in the app. Shown as help
# tooltips next to inputs and as a glossary on the About page.
GLOSSARY = {
    "TL/m²": "Price per square metre: the total price divided by the parcel area.",
    "KAKS (emsal)": "Floor area ratio: how much floor area may be built, as a multiple of the parcel area. "
                    "KAKS 0.30 on a 500 m² parcel allows 150 m² of floor area in total. More building rights "
                    "usually make a parcel more valuable. Farmland often has no KAKS.",
    "Gabari": "The maximum building height in metres allowed by the zoning plan.",
    "Zoning (imar durumu)": "What the parcel may be used for under the zoning plan: housing, commerce, villas, "
                            "farming and so on.",
    "Title deed (tapu durumu)": "Separate parcel: the whole parcel has its own title. Shared title (hisseli): "
                                "several owners share one title, which usually lowers the price per m².",
    "Standard parcel": "A 500 m² residential parcel with KAKS 0.30 and a 6.5 m height limit, sold by its owner. "
                       "The maps value this same parcel everywhere, so only the location changes the value.",
    "Price index": "The value of a location compared with a typical location in Gölbaşı. 100 = the district "
                   "median, 150 = 50 % above it, 70 = 30 % below it.",
    "Underpriced / Fair / Overpriced": "The asking price compared with the model's estimate for the same parcel. "
                                       "Within ±15 % = Fair; more than 15 % below = Underpriced (a possible "
                                       "bargain); more than 15 % above = Overpriced.",
    "Spatial cross-validation": "The model is tested on areas (2 km blocks) that it never saw during training, "
                                "so the accuracy is not inflated by similar listings next door.",
    "R²": "The share of the differences in price that the model explains: 1 = perfect, 0 = no better than "
          "always guessing the average.",
}


def page_intro(title: str, what: str, steps: list[str] | None = None):
    """Page title plus a short box that says what the page does and how to use it."""
    st.subheader(title)
    body = f"**What this page does:** {what}"
    if steps:
        body += "\n\n**How to use it:**\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(steps, 1))
    st.info(body)


def explain(text: str):
    """A plain-language sentence that explains the result shown above it."""
    st.markdown(f"<div style='background:#f3f6fa;border-left:4px solid #2f6f9f;padding:8px 12px;"
                f"margin:8px 0;border-radius:4px'>{text}</div>", unsafe_allow_html=True)


def class_legend() -> str:
    """Inline legend of the listing dot colours."""
    parts = [f"<span style='color:{S.CLASS_COLORS[k]};font-size:1.1rem'>●</span> {k}"
             for k in ("Underpriced", "Fair", "Overpriced")]
    return " &nbsp; ".join(parts)


# ---------------------------------------------------------------------------
# Header and footer (shown on every page)
# ---------------------------------------------------------------------------
def header():
    members = " · ".join(f"{n} ({no})" for n, no in C.GROUP_MEMBERS)
    st.markdown(
        f"""
        <div style="border-bottom:2px solid #2f6f9f;padding-bottom:6px;margin-bottom:10px">
          <div style="font-size:1.45rem;font-weight:700;color:#1f3b57">{C.PROJECT_TITLE}</div>
          <div style="font-size:0.95rem">Study area: {C.STUDY_AREA_NAME} &nbsp;|&nbsp; {C.COURSE}</div>
          <div style="font-size:0.95rem"><b>Group members:</b> {members}</div>
          <div style="font-size:0.95rem"><b>Supervisor:</b> {C.SUPERVISOR}</div>
        </div>""",
        unsafe_allow_html=True,
    )
    if dataset_paths()["mode"] == "synthetic":
        st.error("DEMO MODE: the app is running on SYNTHETIC test data generated by "
                 "`src/make_synthetic_sample.py`. These are not real listings or real land values.")


def footer():
    b = S.bundle()
    st.divider()
    st.caption(f"⚠️ {C.DISCLAIMER}")
    st.caption(f"Model: {b.label} {b.version}, trained {b.trained_at} on {b.n_train} listings. "
               f"All processing runs on this application's own backend; no external data service is "
               f"called. {C.PROJECT_TITLE} · Supervisor: {C.SUPERVISOR}")


def sidebar() -> tuple[str, str]:
    st.sidebar.markdown(f"**{C.PROJECT_TITLE}**")
    st.sidebar.caption(" · ".join(n for n, _ in C.GROUP_MEMBERS) + f"\n\nSupervisor: {C.SUPERVISOR}")
    page = st.sidebar.radio("Page", PAGES)
    basemap = st.sidebar.selectbox("Background map (optional)", list(M.BASEMAPS), index=1,
                                   help="The background map is only decoration. Choose 'None' to run "
                                        "without any online service.")
    b = S.bundle()
    st.sidebar.markdown(f"**Model:** {b.label} `{b.version}`  \n"
                        f"Trained: {b.trained_at}  \n"
                        f"Spatial-CV R²: {b.metrics.get('spatial_cv', {}).get('R2', float('nan')):.3f}")
    return page, basemap


def map_center():
    g = S.grid()
    return [float(g[C.COL_LAT].median()), float(g[C.COL_LON].median())]


# Readable names for table columns and map pop-ups.
DISPLAY = {
    "zoning": "Zoning", C.COL_AREA: "Area (m²)", C.COL_PRICE: "Asking price (TL)",
    C.COL_TARGET: "Asking price (TL/m²)", "predicted_tl_m2": "Model estimate (TL/m²)",
    "value_class": "Value class", "kaks": "KAKS (emsal)", "gabari": "Gabari (m)",
    "title_deed": "Title deed", "from_whom": "Listed by", C.COL_DATE: "Date recorded",
    "dist_m": "Distance (m)", "asking/predicted %": "Asking / estimate (%)",
    C.COL_LAT: "Latitude", C.COL_LON: "Longitude",
}

PARCEL_POPUP = ["zoning", C.COL_AREA, C.COL_PRICE, C.COL_TARGET, "predicted_tl_m2", "value_class",
                "kaks", "gabari", "title_deed", "from_whom", C.COL_DATE]


def parcel_inputs(prefix: str, defaults: dict | None = None) -> dict:
    d = {**C.REFERENCE_PARCEL, **(defaults or {})}
    st.caption("Parcel details. The starting values describe the standard example parcel (500 m², residential, "
               "KAKS 0.30); replace them with the details of the parcel you want to value. Hover over the ⓘ "
               "icons for explanations.")
    c1, c2, c3 = st.columns(3)
    zoning_opts = C.CATEGORICAL_FEATURES["zoning"]
    title_opts = C.CATEGORICAL_FEATURES["title_deed"]
    who_opts = C.CATEGORICAL_FEATURES["from_whom"]
    zoning = c1.selectbox("Zoning (imar durumu)", zoning_opts,
                          index=zoning_opts.index(d["zoning"]) if d["zoning"] in zoning_opts else 0, key=f"{prefix}_z",
                          help=GLOSSARY["Zoning (imar durumu)"])
    area = c1.number_input("Parcel area (m²)", 20.0, 2_000_000.0, float(d[C.COL_AREA]), step=50.0, key=f"{prefix}_a",
                           help="The size of the parcel (or of the share for sale) in square metres.")
    kaks_known = c2.checkbox("The parcel has a KAKS (emsal) value", value=(d.get("kaks") or -1) >= 0,
                             key=f"{prefix}_kk",
                             help="Untick this when the listing gives no KAKS / emsal, which is common for "
                                  "farmland. The model then treats KAKS as 'not stated'.")
    kaks = c2.number_input("KAKS (emsal)", 0.0, 5.0, max(float(d.get("kaks") or 0.3), 0.0), step=0.05,
                           key=f"{prefix}_k", disabled=not kaks_known, help=GLOSSARY["KAKS (emsal)"])
    gabari = c2.number_input("Gabari, height limit (m); 0 = not stated", 0.0, 60.0,
                             max(float(d.get("gabari") or 0.0), 0.0), step=0.5, key=f"{prefix}_g",
                             help=GLOSSARY["Gabari"])
    title = c3.selectbox("Title deed (tapu durumu)", title_opts,
                         index=title_opts.index(d["title_deed"]) if d["title_deed"] in title_opts else 0,
                         key=f"{prefix}_t", help=GLOSSARY["Title deed (tapu durumu)"])
    who = c3.selectbox("Listed by (kimden)", who_opts,
                       index=who_opts.index(d["from_whom"]) if d["from_whom"] in who_opts else 0, key=f"{prefix}_w",
                       help="Who published the listing: the owner, a real-estate office, a construction company "
                            "or a bank.")
    return {"zoning": zoning, C.COL_AREA: area, "kaks": kaks if kaks_known else -1.0,
            "gabari": gabari if gabari > 0 else -1.0, "title_deed": title, "from_whom": who}


def clicked_point(out) -> tuple[float, float] | None:
    if not out:
        return None
    obj = out.get("last_object_clicked")
    clk = out.get("last_clicked")
    p = clk or obj
    if p and p.get("lat") is not None:
        return float(p["lng"]), float(p["lat"])
    return None


def nearest_listing(lp: pd.DataFrame, lon, lat):
    d = np.hypot((lp[C.COL_LON] - lon) * np.cos(np.radians(lat)), lp[C.COL_LAT] - lat) * 111_320
    i = int(np.argmin(d))
    return lp.iloc[i], float(d.iloc[i])


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_map(basemap):
    page_intro(
        "Map & valuation",
        "Shows the estimated land value across Gölbaşı and gives a value for any location you click.",
        ["Choose a colour layer: the value in TL/m², or the price index (100 = a typical location).",
         "Click anywhere on the map. The estimate appears on the right.",
         "On the right, replace the example parcel details with your own parcel; the estimate updates.",
         "To check whether a listing's asking price is fair, use the Fair-price check page."])
    g = S.grid(); pred, idx, med = S.grid_prediction(); lp = S.listing_predictions()
    left, right = st.columns([3, 2])
    with left:
        layer = st.radio("Colour layer", ["Predicted TL/m²", "Price index", "None"], horizontal=True,
                         help="Both layers show the standard parcel: " + GLOSSARY["Standard parcel"])
        m = M.base_map(map_center(), 12, basemap, S.boundary())
        if layer == "Predicted TL/m²":
            vmin, vmax = np.percentile(pred, 2), np.percentile(pred, 98)
            rgba, b = M.grid_image(g[C.COL_LON], g[C.COL_LAT], pred, vmin=vmin, vmax=vmax)
            M.add_overlay(m, rgba, b, "Predicted TL/m²")
            M.add_legend(m, "Predicted TL/m²", M.continuous_legend_items(vmin, vmax))
        elif layer == "Price index":
            M.index_overlay(m, g[C.COL_LON], g[C.COL_LAT], idx)
            M.add_legend(m, "Price index", M.INDEX_LEGEND)
        M.add_listings(m, lp, "value_class", S.CLASS_COLORS, popup_cols=PARCEL_POPUP, labels=DISPLAY)
        out = st_folium(m, height=560, use_container_width=True, key="map_main",
                        returned_objects=["last_clicked", "last_object_clicked"])
        st.markdown("**Dots = listings**, coloured by their asking price compared with the model's estimate: "
                    + class_legend() + " (±15 % = Fair). Click a dot to see its details.", unsafe_allow_html=True)
    with right:
        pt = clicked_point(out)
        if pt is None:
            st.info("Click on the map to value a location.")
            st.metric("Study-area median (standard parcel)", f"{med:,.0f} TL/m²")
            return
        lon, lat = pt
        st.session_state["last_point"] = pt
        st.markdown(f"**Location:** {lat:.5f} N, {lon:.5f} E")
        parcel = parcel_inputs("map")
        r = S.predict_point(lon, lat, parcel)
        if not r["inside"]:
            st.warning("This point is outside the study area grid; the prediction uses the nearest cell "
                       "and is not reliable.")
        c1, c2 = st.columns(2)
        c1.metric("Predicted unit value", f"{r['unit_tl_m2']:,.0f} TL/m²")
        c2.metric("Price index", f"{r['index']:.0f}", help="Study-area median = 100")
        st.metric("Predicted value of the whole parcel", S.fmt_tl(r["unit_tl_m2"] * parcel[C.COL_AREA]))
        diff = r["index"] - 100
        where = (f"{abs(diff):.0f} % more expensive than" if diff > 0.5 else
                 f"{abs(diff):.0f} % cheaper than" if diff < -0.5 else "about the same as")
        explain(f"A {parcel[C.COL_AREA]:,.0f} m² {parcel['zoning'].lower()} parcel at this point is estimated at "
                f"<b>{r['unit_tl_m2']:,.0f} TL/m²</b>, about <b>{S.fmt_tl(r['unit_tl_m2'] * parcel[C.COL_AREA])}</b> "
                f"in total. With a price index of {r['index']:.0f}, this location is {where} a typical location "
                f"in Gölbaşı (index 100).")
        lst, dist = nearest_listing(lp, lon, lat)
        with st.expander(f"Nearest listing ({dist:,.0f} m away)", expanded=dist < 60):
            if pd.notna(lst.get("ratio_ask_to_pred")):
                pct = (lst["ratio_ask_to_pred"] - 1) * 100
                st.markdown(f"Its asking price is **{abs(pct):.0f} % {'above' if pct >= 0 else 'below'}** the "
                            f"model's estimate, so it is classed as **{lst['value_class']}**.")
            st.dataframe(lst[[c for c in PARCEL_POPUP if c in lst.index]].rename(DISPLAY).to_frame("value"),
                         width="stretch")
        with st.expander("Location features used by the model (from the local feature store)"):
            feats = {k: v for k, v in r["features"].items() if k not in ("inside_grid",)}
            st.dataframe(pd.Series(feats, name="value").to_frame(), width="stretch")


def page_fair_price(basemap):
    page_intro(
        "Fair-price check for buyers",
        "Tells you whether an asking price is reasonable by comparing it with the model's estimate for the "
        "same parcel.",
        ["Choose a listing from the dataset, or choose 'Enter a new parcel'.",
         "For a new parcel: click its location on the map, then replace the example details and the example "
         "asking price with the real ones.",
         "Read the verdict under the numbers: Underpriced, Fair or Overpriced."])
    tol = st.slider("Fair band (± % around the predicted value)", 5, 30, int(C.FAIR_PRICE_TOLERANCE * 100),
                    help="How far the asking price may be from the model's estimate and still count as fair. "
                         "15 % is the default of this project.") / 100
    lp = S.listing_predictions()
    mode = st.radio("Parcel", ["Select an existing listing", "Enter a new parcel"], horizontal=True)
    if mode == "Select an existing listing":
        labels = [f"Listing {i + 1} · {r.zoning} · {r[C.COL_AREA]:,.0f} m² · asking {r[C.COL_PRICE]:,.0f} TL"
                  for i, r in lp.iterrows()]
        i = st.selectbox("Listing", range(len(lp)), format_func=lambda k: labels[k])
        r = lp.iloc[i]
        lon, lat = float(r[C.COL_LON]), float(r[C.COL_LAT])
        parcel = {k: r[k] for k in ("zoning", C.COL_AREA, "kaks", "gabari", "title_deed", "from_whom") if k in r.index}
        asking = float(r[C.COL_PRICE])
        pred_unit = float(r["predicted_tl_m2"])
        st.caption("For listings in the dataset the prediction is spatial out-of-fold: the model that "
                   "values this listing was trained without the listings in its 2 km block.")
    else:
        last = st.session_state.get("last_point")
        st.write("Click the parcel location on the map, or type the coordinates.")
        m = M.base_map(map_center(), 12, basemap, S.boundary())
        if last:
            import folium
            folium.Marker([last[1], last[0]]).add_to(m)
        out = st_folium(m, height=380, use_container_width=True, key="map_fair", returned_objects=["last_clicked"])
        pt = clicked_point(out) or last or (map_center()[1], map_center()[0])
        st.session_state["last_point"] = pt
        c1, c2 = st.columns(2)
        lat = c1.number_input("Latitude", value=float(pt[1]), format="%.6f",
                              help="Filled in from your click on the map; you can also type it.")
        lon = c2.number_input("Longitude", value=float(pt[0]), format="%.6f",
                              help="Filled in from your click on the map; you can also type it.")
        parcel = parcel_inputs("fair")
        asking = st.number_input("Asking price of the whole parcel (TL), example value: replace it", 1_000.0, 1e11,
                                 2_500_000.0, step=50_000.0,
                                 help="The total price the seller asks for the parcel, not the price per m².")
        res = S.predict_point(lon, lat, parcel)
        pred_unit = res["unit_tl_m2"]
        if not res["inside"]:
            st.warning("The location is outside the study area; the result is not reliable.")

    area = float(parcel[C.COL_AREA])
    pred_total = pred_unit * area
    ratio = asking / pred_total
    label = S.value_class(ratio, tol)
    color = S.CLASS_COLORS[label]
    c1, c2, c3 = st.columns(3)
    c1.metric("Asking price", S.fmt_tl(asking), f"{asking / area:,.0f} TL/m²", delta_color="off")
    c2.metric("Predicted value", S.fmt_tl(pred_total), f"{pred_unit:,.0f} TL/m²", delta_color="off")
    c3.metric("Asking / predicted", f"{ratio * 100:.0f} %", f"{(ratio - 1) * 100:+.0f} %", delta_color="inverse")
    st.markdown(f"<div style='font-size:1.6rem;font-weight:700;color:{color}'>{label.upper()}</div>"
                f"<div>Fair band: {pred_total * (1 - tol):,.0f} – {pred_total * (1 + tol):,.0f} TL "
                f"(±{tol * 100:.0f} %)</div>", unsafe_allow_html=True)
    pct = (ratio - 1) * 100
    if label == "Fair":
        verdict = (f"is within ±{tol * 100:.0f} % of the estimate, so it is <b>fair</b>")
    elif label == "Overpriced":
        verdict = (f"is more than {tol * 100:.0f} % above the estimate, so it is <b>overpriced</b>; "
                   f"a fair price would be at most {S.fmt_tl(pred_total * (1 + tol))}")
    else:
        verdict = (f"is more than {tol * 100:.0f} % below the estimate, so it is <b>underpriced</b>, a possible "
                   f"bargain (check the listing for a reason, such as a shared title)")
    explain(f"The asking price ({S.fmt_tl(asking)}) is <b>{abs(pct):.0f} % {'above' if pct >= 0 else 'below'}</b> "
            f"the model's estimate for this parcel ({S.fmt_tl(pred_total)}). It {verdict}.")
    near = lp.assign(dist_m=np.hypot((lp[C.COL_LON] - lon) * np.cos(np.radians(lat)), lp[C.COL_LAT] - lat) * 111_320)
    near = near[near["dist_m"] > 1].nsmallest(5, "dist_m")
    st.markdown("**Comparable listings nearby** (the five closest listings, to compare prices)")
    st.dataframe(near[["dist_m", "zoning", C.COL_AREA, C.COL_PRICE, C.COL_TARGET, "predicted_tl_m2", "value_class"]]
                 .round(0).rename(columns=DISPLAY), width="stretch", hide_index=True)


def page_search(basemap):
    page_intro(
        "Search listings by budget, area and zoning",
        "Finds listings that match your budget and needs, best value first.",
        ["Set your maximum budget, the parcel size and the zoning types you want.",
         "Choose which value classes to show (Underpriced and Fair are selected by default).",
         "The numbered points on the map match the rows of the table: 1 is the best value for money."])
    lp = S.listing_predictions()
    c1, c2, c3 = st.columns(3)
    budget = c1.number_input("Maximum budget (TL)", 0.0, 1e11, float(np.percentile(lp[C.COL_PRICE], 75)), step=100_000.0)
    amin, amax = c2.slider("Area (m²)", 0, int(lp[C.COL_AREA].quantile(0.99)) + 1,
                           (0, int(lp[C.COL_AREA].quantile(0.99)) + 1))
    zonings = c3.multiselect("Zoning", sorted(lp["zoning"].unique()), default=sorted(lp["zoning"].unique()))
    classes = st.multiselect("Value class", ["Underpriced", "Fair", "Overpriced"], default=["Underpriced", "Fair"],
                             help=GLOSSARY["Underpriced / Fair / Overpriced"])
    top = st.slider("Show the best N options", 5, 100, 20)
    f = lp[(lp[C.COL_PRICE] <= budget) & lp[C.COL_AREA].between(amin, amax) & lp["zoning"].isin(zonings)
           & lp["value_class"].isin(classes)].sort_values("ratio_ask_to_pred")
    st.write(f"**{len(f)}** listings match. Best value first: listings whose asking price is lowest compared "
             f"with the model's estimate come first.")
    best = f.head(top).reset_index(drop=True)
    m = M.base_map(map_center(), 12, basemap, S.boundary())
    M.add_listings(m, lp, "value_class", {k: "#cccccc" for k in S.CLASS_COLORS}, name="All listings", radius=3)
    M.add_listings(m, best, "value_class", S.CLASS_COLORS, name="Best options", radius=7, popup_cols=PARCEL_POPUP,
                   labels=DISPLAY)
    import folium
    for i, r in best.iterrows():
        folium.Marker([r[C.COL_LAT], r[C.COL_LON]], icon=folium.DivIcon(
            html=f"<div style='font-size:11px;font-weight:700;color:#000;margin:-18px 0 0 6px'>{i + 1}</div>")).add_to(m)
    M.add_legend(m, "Value class", [(k, S.CLASS_COLORS[k]) for k in ("Underpriced", "Fair", "Overpriced")])
    st_folium(m, height=520, use_container_width=True, key="map_search", returned_objects=[])
    show = best.copy()
    show.index = show.index + 1
    show["asking/predicted %"] = (show["ratio_ask_to_pred"] * 100).round(0)
    st.dataframe(show[["zoning", C.COL_AREA, C.COL_PRICE, C.COL_TARGET, "predicted_tl_m2", "asking/predicted %",
                       "value_class", "kaks", "title_deed", C.COL_LAT, C.COL_LON]].round(1).rename(columns=DISPLAY),
                 width="stretch")


def page_scenarios(basemap):
    page_intro(
        "Scenarios: what if?",
        "Shows how land values would change if something new were built nearby, or if the building rights "
        "(KAKS / emsal) or the zoning of a parcel changed. The model re-calculates the value with the change.",
        ["Pick one of the three tabs below.",
         "Make the change (place a new facility, or set a new KAKS or zoning).",
         "Compare 'Current' (today) with 'Scenario' (after the change)."])
    tab1, tab2, tab3 = st.tabs(["New facility (metro, park, ...)", "Change emsal / zoning of a parcel",
                                "Change emsal for the whole area"])
    g = S.grid(); b = S.bundle(); pred, idx, med = S.grid_prediction()

    with tab1:
        cols = scenario_columns(g.columns)
        if not cols:
            st.warning("The feature grid has no distance columns that the scenario tool can change.")
        else:
            st.markdown("Imagine a new metro station, park, school, hospital or main road. Pick its type, **click "
                        "on the map where it would be built**, then press **Run scenario**. The map then shows how "
                        "the value of nearby land would change: green = value goes up, red = value goes down.")
            kind = st.selectbox("Facility type", list(cols),
                                help="The model recalculates the distance from every nearby cell to the nearest "
                                     "facility of this type and predicts the value again.")
            m = M.base_map(map_center(), 12, basemap, S.boundary())
            pt = st.session_state.get("scenario_point")
            if pt:
                import folium
                folium.Marker([pt[1], pt[0]], tooltip="New facility", icon=folium.Icon(color="red")).add_to(m)
            ch = st.session_state.get("scenario_change")
            if ch is not None and ch["kind"] == kind and ch["point"] == pt:
                rgba, bnd = M.grid_image(ch["lon"], ch["lat"], ch["pct"], cmap="RdYlGn", vmin=-ch["vmax"], vmax=ch["vmax"])
                M.add_overlay(m, rgba, bnd, "Change (%)")
                M.add_legend(m, "Change in value (%)", M.continuous_legend_items(-ch["vmax"], ch["vmax"], "RdYlGn", unit="%"))
            out = st_folium(m, height=500, use_container_width=True, key="map_scen", returned_objects=["last_clicked"])
            new_pt = clicked_point(out)
            if new_pt and new_pt != pt:
                st.session_state["scenario_point"] = new_pt
                st.rerun()
            if pt and st.button("Run scenario", type="primary"):
                col = cols[kind]
                g2 = with_new_facility(g, col, pt[0], pt[1])
                changed = np.flatnonzero(g2[col].to_numpy() < g[col].to_numpy() - 1e-6)
                if len(changed) == 0:
                    st.info("The new facility is not closer than the existing ones to any cell.")
                else:
                    new = predict_grid(b, g2.iloc[changed])
                    pct = 100 * (new / pred[changed] - 1)
                    st.session_state["scenario_change"] = {
                        "kind": kind, "point": pt, "lon": g[C.COL_LON].to_numpy()[changed],
                        "lat": g[C.COL_LAT].to_numpy()[changed], "pct": pct,
                        "vmax": float(max(np.percentile(np.abs(pct), 99), 1.0))}
                    st.rerun()
            if ch is not None and ch["kind"] == kind and ch["point"] == pt:
                from src.features_local import lonlat_to_xy
                x0, y0 = lonlat_to_xy(pt[0], pt[1])
                xs, ys = lonlat_to_xy(ch["lon"], ch["lat"])
                dist = np.hypot(xs - x0, ys - y0)
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Cells affected", f"{len(ch['pct']):,}")
                c2.metric("Mean change, within 1 km", f"{ch['pct'][dist <= 1000].mean():+.1f} %" if (dist <= 1000).any() else "-")
                c3.metric("Mean change, 1-3 km", f"{ch['pct'][(dist > 1000) & (dist <= 3000)].mean():+.1f} %"
                          if ((dist > 1000) & (dist <= 3000)).any() else "-")
                c4.metric("Largest change", f"{ch['pct'].max():+.1f} %")
                near = ch['pct'][dist <= 1000]
                if len(near):
                    explain(f"Building a new <b>{kind.lower()}</b> here would change the value of land within 1 km "
                            f"by <b>{near.mean():+.1f} %</b> on average, according to the model. Land farther "
                            f"away is affected less, because other facilities of this type are already closer.")
                st.caption("Distances of the affected cells were recomputed locally as min(old distance, "
                           "distance to the new facility); the model then re-predicted those cells.")

    with tab2:
        st.markdown("Take one parcel and change its **building rights (KAKS / emsal)** or its **zoning**. "
                    "KAKS is how much floor area may be built: KAKS 0.30 on a 500 m² parcel allows 150 m². "
                    "**Current** is the value with the parcel details below; **Scenario** is the value with "
                    "the new KAKS and zoning.")
        pt = st.session_state.get("last_point") or (map_center()[1], map_center()[0])
        st.write(f"Parcel location: {pt[1]:.5f} N, {pt[0]:.5f} E (click a location on the "
                 f"'Map & valuation' page to change it).")
        parcel = parcel_inputs("scen")
        base = S.predict_point(pt[0], pt[1], parcel)["unit_tl_m2"]
        st.markdown("**The change to test**")
        new_kaks = st.slider("New KAKS (emsal)", 0.05, 3.0, 0.6 if parcel["kaks"] < 0 else min(parcel["kaks"] + 0.3, 3.0), 0.05,
                             help=GLOSSARY["KAKS (emsal)"])
        new_zoning = st.selectbox("New zoning", C.CATEGORICAL_FEATURES["zoning"],
                                  index=C.CATEGORICAL_FEATURES["zoning"].index(parcel["zoning"]),
                                  help=GLOSSARY["Zoning (imar durumu)"])
        after = S.predict_point(pt[0], pt[1], {**parcel, "kaks": new_kaks, "zoning": new_zoning})["unit_tl_m2"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Current", f"{base:,.0f} TL/m²")
        c2.metric("Scenario", f"{after:,.0f} TL/m²", f"{(after / base - 1) * 100:+.1f} %")
        c3.metric("Parcel value change", S.fmt_tl((after - base) * parcel[C.COL_AREA]))
        chg = (after / base - 1) * 100
        explain(f"With KAKS <b>{new_kaks:.2f}</b> and <b>{new_zoning.lower()}</b> zoning, this parcel would be worth "
                f"<b>{after:,.0f} TL/m²</b> instead of {base:,.0f} TL/m² ({chg:+.1f} %), a change of "
                f"<b>{S.fmt_tl((after - base) * parcel[C.COL_AREA])}</b> for the whole parcel.")
        st.markdown("**Value at every KAKS level** (same location and zoning)")
        ks = np.round(np.arange(0.05, 2.05, 0.05), 2)
        rows = [{"KAKS": k, "TL/m²": S.predict_point(pt[0], pt[1], {**parcel, "kaks": float(k), "zoning": new_zoning})["unit_tl_m2"]}
                for k in ks]
        st.line_chart(pd.DataFrame(rows).set_index("KAKS"))
        st.caption("Tree models are flat outside the range of the training data; values for KAKS levels "
                   "that do not occur in the listings are not reliable.")

    with tab3:
        st.markdown("Give the standard parcel the same KAKS everywhere in the district and see how the whole "
                    "value map would change, for example if the plan allowed more building everywhere.")
        k = st.slider("KAKS of the standard parcel everywhere", 0.05, 2.0, float(C.REFERENCE_PARCEL["kaks"]), 0.05,
                      help=GLOSSARY["KAKS (emsal)"])
        if st.button("Predict the whole area with this KAKS"):
            new = predict_grid(b, g, {"kaks": k})
            st.session_state["area_kaks"] = (k, new)
        if "area_kaks" in st.session_state:
            k_, new = st.session_state["area_kaks"]
            st.metric(f"Study-area median at KAKS {k_}", f"{np.median(new):,.0f} TL/m²",
                      f"{(np.median(new) / med - 1) * 100:+.1f} % vs KAKS {C.REFERENCE_PARCEL['kaks']}")
            m = M.base_map(map_center(), 11, basemap, S.boundary())
            pct = 100 * (new / pred - 1)
            v = float(max(np.percentile(np.abs(pct), 98), 1))
            rgba, bnd = M.grid_image(g[C.COL_LON], g[C.COL_LAT], pct, cmap="RdYlGn", vmin=-v, vmax=v)
            M.add_overlay(m, rgba, bnd, "Change (%)")
            M.add_legend(m, "Change in value (%)", M.continuous_legend_items(-v, v, "RdYlGn", unit="%"))
            st_folium(m, height=450, use_container_width=True, key="map_kaks", returned_objects=[])


def page_index(basemap):
    g = S.grid(); pred, idx, med = S.grid_prediction()
    page_intro(
        "Land price index map (study-area median = 100)",
        f"Compares every 30 m cell with a typical location in Gölbaşı. 100 = the district median "
        f"({med:,.0f} TL/m² for the standard parcel), 150 = 50 % more expensive, 70 = 30 % cheaper.",
        ["Read the colours with the legend: blue = cheaper than typical, red = more expensive.",
         "The bar chart under the map shows how much of the district falls in each class."])
    nb = S.neighbourhoods()
    unit = st.radio("Show by", ["Grid cell (30 m)"] + (["Neighbourhood (mahalle)"] if nb is not None else []),
                    horizontal=True)
    m = M.base_map(map_center(), 12, basemap, S.boundary())
    if unit.startswith("Grid"):
        M.index_overlay(m, g[C.COL_LON], g[C.COL_LAT], idx)
    else:
        import folium
        from src.value_map import neighbourhood_index, INDEX_BREAKS, INDEX_COLORS
        gp = pd.DataFrame({C.COL_LON: g[C.COL_LON], C.COL_LAT: g[C.COL_LAT], "predicted_tl_m2": pred})
        nbi = neighbourhood_index(gp, nb, med)

        def color(v):
            if v is None or pd.isna(v):
                return "#cccccc"
            return INDEX_COLORS[np.searchsorted(INDEX_BREAKS, v, side="right") - 1]
        folium.GeoJson(nbi.__geo_interface__, name="Neighbourhood index",
                       style_function=lambda f: {"fillColor": color(f["properties"].get("price_index")),
                                                 "color": "#333", "weight": 1, "fillOpacity": 0.7},
                       tooltip=folium.GeoJsonTooltip(["name", "price_index", "median_tl_m2"],
                                                     aliases=["Neighbourhood", "Index", "Median TL/m²"],
                                                     localize=True)).add_to(m)
        st.dataframe(nbi.drop(columns="geometry").sort_values("price_index", ascending=False).round(1),
                     width="stretch", hide_index=True)
    M.add_legend(m, "Price index", M.INDEX_LEGEND)
    st_folium(m, height=560, use_container_width=True, key="map_index", returned_objects=[])
    share = index_class(idx).value_counts(normalize=True).reindex(INDEX_LABELS) * 100
    st.markdown("**How much of Gölbaşı falls in each price class** (share of the 30 m cells, %)")
    st.bar_chart(share.rename("Share of the study area (%)"))
    explain(f"{share.iloc[-1]:.0f} % of the district is more than 60 % above the typical location (index over "
            f"160) and {share.iloc[0]:.0f} % is more than 30 % below it (index under 70).")


def page_upload(basemap):
    page_intro(
        "Upload data & update the model",
        "Lets you add new listings or new facilities and retrain the model with them, then compare the old "
        "and the new model.",
        ["Tab 1: download the template, fill in new listings and upload the file. Errors are listed by row.",
         "Tab 2 (optional): upload new facilities such as a planned metro station or park.",
         "Tab 3: retrain the model and compare its accuracy and maps before and after. You can switch back "
         "to an earlier model version at the bottom."])
    tab1, tab2, tab3 = st.tabs(["1 · New listings", "2 · New feature data", "3 · Update the model"])
    tmpl = pd.DataFrame([{C.COL_PRICE: 2_750_000, C.COL_AREA: 500, "zoning": "Residential", "kaks": 0.3,
                          "gabari": 6.5, "title_deed": "Separate Parcel", "from_whom": "Owner",
                          C.COL_LAT: 39.7881, C.COL_LON: 32.8062, C.COL_DATE: datetime.now().strftime("%Y-%m-%d")}])
    with tab1:
        st.markdown(
            "Upload new listings (labels) as **CSV** or **GeoJSON** (Point geometries, WGS84). Required columns: "
            f"`{C.COL_LAT}`, `{C.COL_LON}` (CSV only), `{C.COL_PRICE}`, `{C.COL_AREA}`, `zoning`. Optional: `kaks`, "
            "`gabari`, `title_deed`, `from_whom`, `date_collected` and any feature column. Missing location features "
            "are computed from the local feature grid. Do not include seller names, phone numbers, listing "
            "numbers or URLs; such columns are removed.")
        c1, c2 = st.columns(2)
        c1.download_button("Download CSV template", tmpl.to_csv(index=False), "listing_template.csv", "text/csv")
        import geopandas as gpd
        gj = gpd.GeoDataFrame(tmpl.drop(columns=[C.COL_LAT, C.COL_LON]),
                              geometry=gpd.points_from_xy(tmpl[C.COL_LON], tmpl[C.COL_LAT]), crs=C.CRS_GEOGRAPHIC)
        c2.download_button("Download GeoJSON template", gj.to_json(), "listing_template.geojson", "application/geo+json")
        f = st.file_uploader("Listing file", type=["csv", "geojson", "json"], key="up_listings")
        if f is not None:
            try:
                raw = read_uploaded_table(f.name, f.getvalue())
                res = validate_listings(raw, S.boundary())
            except Exception as e:  # noqa: BLE001
                st.error(f"The file could not be read: {e}")
                res = None
            if res is not None:
                for e in res.errors:
                    st.error(e)
                for w in res.warnings:
                    st.warning(w)
                if res.ok:
                    data = S.store().fill_features(res.data)
                    st.success(f"{len(data)} valid listing(s). Location features were added from the local grid.")
                    st.dataframe(data.head(50), width="stretch")
                    if st.button("Add these listings to the dataset", type="primary"):
                        C.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
                        old = pd.read_csv(S.UPLOADED_LISTINGS) if S.UPLOADED_LISTINGS.exists() else pd.DataFrame()
                        pd.concat([old, data.drop(columns=["inside_grid"], errors="ignore")], ignore_index=True)\
                            .to_csv(S.UPLOADED_LISTINGS, index=False)
                        st.session_state["pending_new"] = len(data)
                        st.cache_data.clear()
                        st.success("Saved. Go to '3 · Update the model' to retrain with the new listings.")
        if S.UPLOADED_LISTINGS.exists():
            n = len(pd.read_csv(S.UPLOADED_LISTINGS))
            st.info(f"{n} uploaded listing(s) are stored on the backend.")
            if st.button("Remove all uploaded listings"):
                S.UPLOADED_LISTINGS.unlink()
                S.clear_caches()
                st.rerun()

    with tab2:
        st.markdown(
            "Upload **new facilities** (for example a new metro station, park, school or hospital) as CSV "
            "(`lon`, `lat`, `type`) or GeoJSON points with a `type` property. The matching distance feature of "
            "every grid cell is recomputed locally, and all maps and predictions use the updated features.")
        cols = scenario_columns(S.grid().columns)
        st.caption("Allowed types: " + ", ".join(f"`{k}` → {v}" for k, v in cols.items()))
        ft = pd.DataFrame([{C.COL_LON: 32.81, C.COL_LAT: 39.79, "type": "Metro / rail station"}])
        st.download_button("Download facility template (CSV)", ft.to_csv(index=False), "facility_template.csv")
        f2 = st.file_uploader("Facility file", type=["csv", "geojson", "json"], key="up_fac")
        if f2 is not None:
            try:
                fac = read_uploaded_table(f2.name, f2.getvalue())
                from src.data_io import harmonise_columns
                fac = harmonise_columns(fac)
                missing = [c for c in (C.COL_LON, C.COL_LAT, "type") if c not in fac.columns]
                if missing:
                    st.error(f"Missing column(s): {missing}")
                else:
                    x0, y0, x1, y1 = C.STUDY_AREA_BBOX
                    bad = ~(fac[C.COL_LON].between(x0, x1) & fac[C.COL_LAT].between(y0, y1))
                    if bad.any():
                        st.error(f"{int(bad.sum())} point(s) are outside the study area and were skipped.")
                    fac = fac[~bad]
                    st.dataframe(fac, width="stretch")
                    if len(fac) and st.button("Apply to the feature grid", type="primary"):
                        g2, msgs = apply_facility_table(S.grid(), fac)
                        for msg in msgs:
                            st.warning(msg)
                        C.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
                        g2.to_parquet(S.UPDATED_GRID, index=False)
                        S.clear_caches()
                        st.success("Feature grid updated. Maps and predictions now use the new distances.")
            except Exception as e:  # noqa: BLE001
                st.error(f"The file could not be read: {e}")
        if S.UPDATED_GRID.exists() and st.button("Restore the original feature grid"):
            S.UPDATED_GRID.unlink()
            S.clear_caches()
            st.rerun()

    with tab3:
        b = S.bundle()
        lf = S.listings_full()
        n_new = int((lf["source"] == "upload").sum())
        pending = max(len(lf) - b.n_train, 0)
        st.write(f"Current model: **{b.label} {b.version}** trained {b.trained_at} on {b.n_train} listings. "
                 f"Listings on the backend: {len(lf)} ({n_new} uploaded); not yet used by this model: **{pending}**.")
        if st.button("Retrain the model with all listings", type="primary", disabled=n_new == 0):
            base = lf[lf["source"] == "original"].drop(columns="source")
            new = S.store().fill_features(lf[lf["source"] == "upload"].drop(columns="source"))
            old_pred, old_idx, old_med = S.grid_prediction()
            with st.spinner("Retraining with spatial block CV ..."):
                nb_, report = retrain(b, base, new, S.grid().head(5))
            S.clear_caches()
            new_pred, new_idx, new_med = S.grid_prediction()
            report["median_before"], report["median_after"] = old_med, new_med
            report["trained_at"] = nb_.trained_at
            st.session_state["retrain_report"] = report
            st.session_state["retrain_maps"] = (old_pred, new_pred)
            st.rerun()
        rep = st.session_state.get("retrain_report")
        if rep:
            st.success(f"New model version **{rep['new_version']}** ({rep['trained_at']}) replaces "
                       f"{rep['previous_version']}. Listings: {rep['n_before']} → {rep['n_after']}.")
            st.markdown("**Model accuracy before and after the update**")
            st.dataframe(before_after_table(rep), width="stretch", hide_index=True)
            c1, c2 = st.columns(2)
            c1.metric("Study-area median before", f"{rep['median_before']:,.0f} TL/m²")
            c2.metric("Study-area median after", f"{rep['median_after']:,.0f} TL/m²",
                      f"{(rep['median_after'] / rep['median_before'] - 1) * 100:+.1f} %")
            old_pred, new_pred = st.session_state["retrain_maps"]
            g = S.grid()
            mc1, mc2 = st.columns(2)
            vmin, vmax = np.percentile(old_pred, 2), np.percentile(old_pred, 98)
            for col, vals, title, key in ((mc1, old_pred, "Before", "m_before"), (mc2, new_pred, "After", "m_after")):
                with col:
                    st.markdown(f"**{title}**")
                    mm = M.base_map(map_center(), 11, basemap, S.boundary())
                    rgba, bnd = M.grid_image(g[C.COL_LON], g[C.COL_LAT], vals, vmin=vmin, vmax=vmax)
                    M.add_overlay(mm, rgba, bnd, title)
                    st_folium(mm, height=360, use_container_width=True, key=key, returned_objects=[])
        st.markdown("**Model versions**")
        reg = pd.DataFrame(registry.list_versions())
        if len(reg):
            reg["spatial CV R²"] = reg["metrics"].map(lambda m: round(m.get("spatial_cv", {}).get("R2", np.nan), 3))
            reg["spatial CV RMSE"] = reg["metrics"].map(lambda m: round(m.get("spatial_cv", {}).get("RMSE_TL_m2", np.nan)))
            st.dataframe(reg[["version", "model", "trained_at", "n_train", "spatial CV R²", "spatial CV RMSE", "notes"]],
                         width="stretch", hide_index=True)
            v = st.selectbox("Active model version", reg["version"].tolist(),
                             index=reg["version"].tolist().index(registry.current_version()))
            if v != registry.current_version() and st.button(f"Use {v}"):
                registry.set_current(v)
                S.clear_caches()
                st.rerun()


def page_performance(_basemap):
    page_intro(
        "Model development and evaluation",
        "Shows how the model was chosen and how accurate it is, for readers who want the technical details.",
        ["The table compares four machine learning models; the one with the lowest error was selected.",
         "The figures show the errors on a map and which features matter most (SHAP)."])
    out = C.OUTPUTS_DIR
    b = S.bundle()
    st.markdown(f"**Active model:** {b.label} {b.version} · parameters: `{b.params or 'defaults'}`")
    if (out / "model_comparison.csv").exists():
        st.markdown("**Comparison of the models** (spatial block cross-validation, TL/m²; test = held-out spatial blocks)")
        st.dataframe(pd.read_csv(out / "model_comparison.csv").drop(columns="key").round(3),
                     width="stretch", hide_index=True)
        st.caption("CV = spatial cross-validation (tested on unseen 2 km blocks); Test = a separate set of "
                   "held-out blocks. R² closer to 1 is better; RMSE, MAE (TL/m²) and MAPE (%) are errors, so lower "
                   "is better. '_log' columns measure the error in relative (percentage) terms.")
    if (out / "training_summary.json").exists():
        s = json.loads((out / "training_summary.json").read_text())
        explain(f"The selected model explains about <b>{s['spatial_cv']['R2_log'] * 100:.0f} %</b> of the "
                f"differences in log price (R² {s['spatial_cv']['R2_log']:.2f}) and {s['spatial_cv']['R2'] * 100:.0f} % "
                f"in TL/m² when it is tested on areas it has never seen. Its typical error is large for single "
                f"parcels (mean absolute error {s['spatial_cv']['MAE_TL_m2']:,.0f} TL/m²), so the app is best "
                f"used to compare locations and prices, not as an exact appraisal.")
        c1, c2, c3 = st.columns(3)
        c1.metric("Spatial CV R² (best model)", f"{s['spatial_cv']['R2']:.3f}", help=GLOSSARY["R²"])
        c2.metric("Random K-fold R² (same model)", f"{s['random_cv_same_model']['R2']:.3f}",
                  help="Random CV ignores spatial autocorrelation and is usually optimistic.")
        if s.get("residual_morans_i"):
            c3.metric("Moran's I of residuals", f"{s['residual_morans_i']['I']:.3f}",
                      help=f"p = {s['residual_morans_i']['p_value']:.3f}; close to 0 means little spatial "
                           f"structure left in the errors.")
    figs = [("figures/model_comparison_rmse.png", "Default vs tuned parameters"),
            ("figures/observed_vs_predicted.png", "Observed vs predicted (out-of-fold)"),
            ("figures/spatial_cv_folds.png", "Spatial CV folds"), ("figures/residual_map.png", "Residual map"),
            ("shap/shap_summary_beeswarm.png", "SHAP summary"), ("shap/shap_importance_bar.png", "SHAP importance")]
    cols = st.columns(2)
    for k, (p, cap) in enumerate(figs):
        if (out / p).exists():
            cols[k % 2].image(str(out / p), caption=cap, width="stretch")
    dep = sorted((out / "shap").glob("shap_dependence_*.png")) if (out / "shap").exists() else []
    if dep:
        st.markdown("**SHAP dependence plots (top features)**")
        cols = st.columns(len(dep[:4]))
        for c, p in zip(cols, dep[:4]):
            c.image(str(p), width="stretch")
    if (out / "tuning_trials.csv").exists():
        with st.expander("All hyper-parameter tuning trials"):
            st.dataframe(pd.read_csv(out / "tuning_trials.csv"), width="stretch")


def page_downloads(_basemap):
    page_intro(
        "Download the valuation results",
        "Lets you download the results for use in Excel, QGIS or ArcGIS.",
        ["CSV files open in Excel; GeoJSON and GeoTIFF files open in GIS software.",
         "Press 'Prepare GeoTIFF files' first to create the raster maps."])
    lp = S.listing_predictions()
    g = S.grid(); pred, idx, med = S.grid_prediction(); b = S.bundle()
    stamp = f"{b.version}_{datetime.now():%Y%m%d}"
    cols = [C.COL_LAT, C.COL_LON, "zoning", C.COL_AREA, C.COL_PRICE, C.COL_TARGET, "kaks", "gabari", "title_deed",
            C.COL_DATE, "predicted_tl_m2", "predicted_total_tl", "ratio_ask_to_pred", "value_class", "price_index"]
    pub = lp[[c for c in cols if c in lp.columns]]
    st.download_button("Listings with predictions (CSV)", pub.to_csv(index=False), f"listing_valuation_{stamp}.csv")
    import geopandas as gpd
    gj = gpd.GeoDataFrame(pub.drop(columns=[C.COL_LAT, C.COL_LON]),
                          geometry=gpd.points_from_xy(pub[C.COL_LON], pub[C.COL_LAT]), crs=C.CRS_GEOGRAPHIC)
    st.download_button("Listings with predictions (GeoJSON)", gj.to_json(), f"listing_valuation_{stamp}.geojson")
    gp = pd.DataFrame({C.COL_GRID_ID: g[C.COL_GRID_ID], C.COL_LON: g[C.COL_LON].round(6), C.COL_LAT: g[C.COL_LAT].round(6),
                       "predicted_tl_m2": pred.round(1), "price_index": idx.round(2)})
    st.download_button("Value map and price index, all grid cells (CSV)", gp.to_csv(index=False),
                       f"value_grid_{stamp}.csv")
    if st.button("Prepare GeoTIFF files"):
        from src.value_map import rasterize_points, write_geotiff
        tmp = C.OUTPUTS_DIR / "downloads"; tmp.mkdir(parents=True, exist_ok=True)
        for name, vals, desc in (("value_map_tl_m2", pred, "predicted unit value (TL/m2)"),
                                 ("price_index", idx, "price index (median = 100)")):
            arr, tr = rasterize_points(g[C.COL_X].to_numpy(), g[C.COL_Y].to_numpy(), vals, C.GRID_RESOLUTION_M)
            write_geotiff(tmp / f"{name}_{stamp}.tif", arr, tr, description=desc)
        st.session_state["tifs"] = [tmp / f"value_map_tl_m2_{stamp}.tif", tmp / f"price_index_{stamp}.tif"]
    for p in st.session_state.get("tifs", []):
        if Path(p).exists():
            st.download_button(f"Download {Path(p).name}", Path(p).read_bytes(), Path(p).name, "image/tiff")
    if (C.OUTPUTS_DIR / "model_comparison.csv").exists():
        st.download_button("Model comparison table (CSV)", (C.OUTPUTS_DIR / "model_comparison.csv").read_bytes(),
                           "model_comparison.csv")
    st.caption("Downloads contain only coordinates, parcel attributes, prices and predictions. Listing numbers, "
               "URLs and seller information are never stored in the application.")


def page_about(_basemap):
    page_intro(
        "About this system",
        "Explains the data, the method and the terms used in this application.")
    st.markdown(f"""
**{C.PROJECT_TITLE}** estimates the unit value of land (TL/m²) in **{C.STUDY_AREA_NAME}** and turns it into
maps and decision-support tools for land buyers, appraisers, municipalities and planners.

**Data**
- *Listings*: "Satılık Arsa" listings collected manually from publicly visible real-estate listings by the group
  members (price, m², zoning, KAKS/emsal, gabari, title deed, listed by, parcel-centroid coordinates). Label:
  `unit_tl_m2 = price_tl / area_m2`. Listing numbers and URLs are kept only in the private report appendix.
- *Remote-sensing features*: Sentinel-2 (NDVI, NDBI, MNDWI), VIIRS night lights, elevation and slope, land cover /
  built-up share and change, prepared once in Google Earth Engine and stored on this backend.
- *Accessibility features*: distances to the city centre, main roads, public transport, schools, hospitals, parks
  and water from OpenStreetMap, computed once and stored on this backend.

**Method**
- Models: Random Forest, Extra Trees, XGBoost and LightGBM on log(TL/m²); random-search hyper-parameter tuning;
  evaluation with spatial block cross-validation (R², RMSE in TL/m²) and held-out spatial blocks; SHAP explanations.
- Value map: the best model predicts a standard parcel in every ~{C.GRID_RESOLUTION_M} m grid cell; the price index
  is 100 × value / study-area median.
- Fair-price check: asking price vs predicted value; within ±{int(C.FAIR_PRICE_TOLERANCE * 100)} % = fair.

**Standalone backend**: the trained model, the data and all processing (upload, validation, feature computation,
retraining, prediction and map generation) run on this application's own server. No Google Earth Engine, Google
Maps or other data API is called while the application runs. The background map is optional; choose "None" in the
sidebar and the system still works.

**Disclaimer**: {C.DISCLAIMER}
""")
    st.markdown("**Glossary**")
    st.markdown("\n".join(f"- **{term}:** {text}" for term, text in GLOSSARY.items()))


ROUTES = {
    "Map & valuation": page_map, "Fair-price check": page_fair_price, "Search listings": page_search,
    "Scenarios": page_scenarios, "Price index map": page_index, "Upload data & update model": page_upload,
    "Model performance": page_performance, "Downloads": page_downloads, "About & data sources": page_about,
}


def main():
    S.ensure_ready()
    header()
    page, basemap = sidebar()
    ROUTES[page](basemap)
    footer()


main()
