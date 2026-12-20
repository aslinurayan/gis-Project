"""Folium map helpers (rendered by streamlit-folium)."""
from __future__ import annotations

import folium
import numpy as np
import pandas as pd
from branca.element import MacroElement, Template
from matplotlib import colormaps
from matplotlib.colors import BoundaryNorm, ListedColormap, Normalize
from pyproj import Transformer

from i18n import num, t
from src import config as C
from src.value_map import INDEX_COLORS, INDEX_LABELS

# Map style shared by every page (matches the app theme in app/ui.py).
BOUNDARY_STYLE = {"color": "#11635c", "weight": 2.8, "fillOpacity": 0}
BOUNDARY_HALO = {"color": "#ffffff", "weight": 6, "opacity": 0.85, "fillOpacity": 0}
MARKER_EDGE = "#ffffff"

_LL_TO_MERC = Transformer.from_crs(C.CRS_GEOGRAPHIC, "EPSG:3857", always_xy=True)
_MERC_TO_LL = Transformer.from_crs("EPSG:3857", C.CRS_GEOGRAPHIC, always_xy=True)

_ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/{}/MapServer/tile/{{z}}/{{y}}/{{x}}"
_ESRI_ATTR = "Tiles &copy; Esri &mdash; "

# Background maps that need no API key (checked against the xyzservices provider list,
# where CARTO basemaps are now marked as needing a key). Name -> (url, attribution, max zoom).
BASEMAPS = {
    "None (works offline)": None,
    "OpenStreetMap": ("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors', 19),
    "Light grey (Esri)": (_ESRI.format("Canvas/World_Light_Gray_Base"),
                          _ESRI_ATTR + "Esri, HERE, Garmin, &copy; OpenStreetMap contributors", 16),
    "Topographic (Esri)": (_ESRI.format("World_Topo_Map"),
                           _ESRI_ATTR + "Esri, HERE, Garmin, FAO, NOAA, USGS, &copy; OpenStreetMap contributors", 19),
    "Satellite (Esri)": (_ESRI.format("World_Imagery"),
                         _ESRI_ATTR + "Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, "
                                      "IGP, UPR-EGP, and the GIS User Community", 19),
}
DEFAULT_BASEMAP = 1  # OpenStreetMap: shows Ankara, the roads and the place names around the parcels


def base_map(center, zoom=12, basemap="OpenStreetMap", boundary=None) -> folium.Map:
    m = folium.Map(location=center, zoom_start=zoom, tiles=None, control_scale=True)
    spec = BASEMAPS.get(basemap)
    if spec is not None:
        url, attr, max_zoom = spec
        folium.TileLayer(tiles=url, attr=attr, name=t(basemap).split(" (")[0], max_zoom=19,
                         max_native_zoom=max_zoom).add_to(m)
    if boundary is not None:
        gj = boundary.to_crs(C.CRS_GEOGRAPHIC).__geo_interface__
        folium.GeoJson(gj, name=t("Study area (outline)"), style_function=lambda f: BOUNDARY_HALO,
                       interactive=False, control=False).add_to(m)
        folium.GeoJson(gj, name=t("Study area boundary"), style_function=lambda f: BOUNDARY_STYLE,
                       interactive=False).add_to(m)
    return m


def finish(m: folium.Map) -> folium.Map:
    """Add the layer switch (top right) as the very last element.

    The layer control's script refers to the layers by name, so it must come
    after them: added earlier, the browser stops with an error and the map
    stays empty. Call this just before st_folium()."""
    folium.LayerControl(position="topright", collapsed=True).add_to(m)
    return m


def grid_image(lon, lat, values, res_m=C.GRID_RESOLUTION_M, cmap="magma_r", vmin=None, vmax=None,
               norm=None, opacity=0.75):
    """Rasterise grid-cell values in Web Mercator and return (RGBA array,
    bounds) for a folium ImageOverlay that lines up exactly with the tiles."""
    x, y = _LL_TO_MERC.transform(np.asarray(lon), np.asarray(lat))
    res = res_m / np.cos(np.radians(np.nanmean(lat)))  # Mercator scale factor
    xmin, ymax = x.min() - res / 2, y.max() + res / 2
    cols = np.floor((x - xmin) / res).astype(int)
    rows = np.floor((ymax - y) / res).astype(int)
    h, w = rows.max() + 1, cols.max() + 1
    s = np.zeros((h, w)); n = np.zeros((h, w))
    np.add.at(s, (rows, cols), values); np.add.at(n, (rows, cols), 1)
    arr = np.where(n > 0, s / np.maximum(n, 1), np.nan)
    if norm is None:
        vmin = np.nanpercentile(values, 2) if vmin is None else vmin
        vmax = np.nanpercentile(values, 98) if vmax is None else vmax
        norm = Normalize(vmin, vmax)
    cm = colormaps[cmap] if isinstance(cmap, str) else cmap
    rgba = (cm(norm(np.nan_to_num(arr, nan=vmin if vmin is not None else 0))) * 255).astype(np.uint8)
    rgba[..., 3] = np.where(np.isnan(arr), 0, int(255 * opacity))
    xmax, ymin = xmin + w * res, ymax - h * res
    lon0, lat0 = _MERC_TO_LL.transform(xmin, ymin)
    lon1, lat1 = _MERC_TO_LL.transform(xmax, ymax)
    return rgba, [[lat0, lon0], [lat1, lon1]]


def add_overlay(m, rgba, bounds, name):
    folium.raster_layers.ImageOverlay(image=rgba, bounds=bounds, name=name, mercator_project=False,
                                      interactive=False, zindex=1).add_to(m)


def index_overlay(m, lon, lat, index_values, opacity=0.7):
    norm = BoundaryNorm([0, 70, 90, 110, 130, 160, 1e9], 6)
    rgba, b = grid_image(lon, lat, index_values, cmap=ListedColormap(INDEX_COLORS), norm=norm, opacity=opacity)
    add_overlay(m, rgba, b, t("Price index (median = 100)"))


def legend_html(title: str, items: list[tuple[str, str]]) -> str:
    rows = "".join(
        f'<div style="display:flex;align-items:center;gap:7px"><span style="display:inline-block;width:13px;'
        f'height:13px;background:{c};border-radius:3px;border:1px solid rgba(0,0,0,0.25)"></span>{l}</div>'
        for l, c in items)
    return (f'<div style="font-family:sans-serif;font-size:12px;line-height:19px;color:#1d2b2a;'
            f'background:rgba(255,255,255,0.94);padding:8px 11px;border-radius:10px;'
            f'border:1px solid #d3ddd8;border-top:3px solid #d9952b;box-shadow:0 2px 6px rgba(0,0,0,0.12)">'
            f'<div style="font-weight:700;margin-bottom:3px">{title}</div>{rows}</div>')


def colorbar_html(title: str, vmin: float, vmax: float, cmap: str = "magma_r", unit: str = "TL/m²") -> str:
    """A small colour bar card for continuous layers (value map, change in %)."""
    cm = colormaps[cmap]
    stops = ", ".join("#%02x%02x%02x" % tuple(int(255 * c) for c in cm(t)[:3]) for t in np.linspace(0, 1, 9))
    mid = (vmin + vmax) / 2
    fmt = (lambda v: num(v, sign=True)) if unit == "%" else (lambda v: num(v))
    return (f'<div style="font-family:sans-serif;font-size:12px;color:#1d2b2a;width:210px;'
            f'background:rgba(255,255,255,0.94);padding:8px 11px;border-radius:10px;border:1px solid #d3ddd8;'
            f'border-top:3px solid #d9952b;box-shadow:0 2px 6px rgba(0,0,0,0.12)">'
            f'<div style="font-weight:700;margin-bottom:5px">{title}</div>'
            f'<div style="height:11px;border-radius:6px;background:linear-gradient(90deg, {stops});'
            f'border:1px solid rgba(0,0,0,0.15)"></div>'
            f'<div style="display:flex;justify-content:space-between;margin-top:3px">'
            f'<span>{fmt(vmin)}</span><span>{fmt(mid)}</span><span>{fmt(vmax)}</span></div>'
            f'<div style="text-align:right;color:#5b6b68">{unit}</div></div>')


def add_colorbar(m, title, vmin, vmax, cmap="magma_r", unit="TL/m²"):
    _add_box(m, colorbar_html(title, vmin, vmax, cmap, unit))


def add_legend(m, title, items):
    _add_box(m, legend_html(title, items))


def _add_box(m, html):
    tpl = Template(f"""
    {{% macro html(this, kwargs) %}}
    <div style="position:absolute;z-index:9999;bottom:24px;right:10px;">{html}</div>
    {{% endmacro %}}""")
    el = MacroElement()
    el._template = tpl
    m.get_root().add_child(el)


INDEX_LEGEND = list(zip(INDEX_LABELS, INDEX_COLORS))


def index_legend() -> list[tuple[str, str]]:
    """The price-index legend in the chosen language."""
    return [(t(label), color) for label, color in INDEX_LEGEND]


def continuous_legend_items(vmin, vmax, cmap="magma_r", n=5, unit="TL/m²"):
    cm = colormaps[cmap]
    vals = np.linspace(vmin, vmax, n)
    return [(f"{num(v)} {unit}", "#%02x%02x%02x" % tuple(int(255 * c) for c in cm((v - vmin) / (vmax - vmin + 1e-9))[:3]))
            for v in vals]


def add_listings(m, df: pd.DataFrame, color_col: str | None = None, colors: dict | None = None,
                 name="Listings", radius=4.5, popup_cols=None, labels: dict | None = None):
    fg = folium.FeatureGroup(name=name)
    popup_cols = popup_cols or []
    labels = labels or {}
    for i, r in df.iterrows():
        color = colors.get(r[color_col], "#333") if color_col and colors else "#333"
        html = "<br>".join(f"<b>{labels.get(c, c)}</b>: {_fmt(r[c])}" for c in popup_cols if c in r.index)
        folium.CircleMarker(
            location=[r[C.COL_LAT], r[C.COL_LON]], radius=radius, color=MARKER_EDGE, weight=1,
            fill=True, fill_color=color, fill_opacity=0.9,
            tooltip=f"#{i}", popup=folium.Popup(html, max_width=280) if html else None,
        ).add_to(fg)
    fg.add_to(m)
    return fg


def _fmt(v):
    if isinstance(v, (float, np.floating)):
        if np.isnan(v):
            return "-"
        return num(v, 2) if abs(v) < 10 else num(v)
    return t(v) if isinstance(v, str) else str(v)
