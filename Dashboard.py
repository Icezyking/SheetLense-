"""
Business Performance Dashboard  -  Phase 2, layout v2
Works on old AND new Streamlit versions.

Run :  streamlit run app.py

Layout (matches the design sketch)
  A  sidebar  : upload, branding, page buttons, column mapping, KPI choice, slicers (hide with the arrow)
  B  logo box          C  company name + page heading
  D  KPI band (K = KPI cards, as many as the user chooses)
  G, H, I, J : four analysis panels (2 x 2)
Pages: 1 Business overview | 2 Product & customer analysis | 3 Location analysis
"""
import base64
import calendar
import html
import inspect
import io
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Business Performance Dashboard", page_icon="📊",
                   layout="wide", initial_sidebar_state="expanded")

# ====================================================================== PALETTE (the user can change it)
# A palette = 6 colours. Everything else (muted text, grid, chart colours) is mixed from them.
PRESETS = {                       # dark / main / secondary / page / panel / accent
    "Earth (default)":  ("#492718", "#582119", "#B07560", "#CDB0A1", "#DDDDCF", "#936645"),
    "Corporate navy":   ("#0B1F44", "#002060", "#5B7DB1", "#E4E9F2", "#FFFFFF", "#2F5597"),
    "Ocean":            ("#0B2545", "#13315C", "#5B8BB5", "#BFD7EA", "#E8F0F6", "#2A6F97"),
    "Forest":           ("#1B3A2B", "#2D6A4F", "#74A57F", "#B7D3BF", "#E7F0E4", "#52796F"),
    "Slate & gold":     ("#222831", "#393E46", "#C9A227", "#D9D9D9", "#F3F1EA", "#8C6D1F"),
    "Plum":             ("#2E1A47", "#4A2C6B", "#A66FB5", "#D8C3E3", "#F1E8F5", "#7B4B94"),
    "Coral":            ("#3B1F2B", "#B23A48", "#E07A5F", "#F4D9C6", "#FBF3EA", "#D1495B"),
}
ROLE_LABELS = ["Sidebar & text", "KPI band & main bars", "Secondary bars", "Page background",
               "Panel background", "Accent (borders, buttons)"]


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    """Blend colour a towards colour b by t (0..1)."""
    return "#%02X%02X%02X" % tuple(int(round(x + (y - x) * t)) for x, y in zip(_rgb(a), _rgb(b)))


def contrast(a, b):
    """WCAG contrast ratio between two colours (4.5 or more is comfortable to read)."""
    def lum(h):
        v = [(c / 255) / 12.92 if c / 255 <= 0.03928 else (((c / 255) + 0.055) / 1.055) ** 2.4 for c in _rgb(h)]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def set_palette(dark, main, second, page, panel, accent):
    global C_DARKEST, C_MAROON, C_MUTED, C_TERRA, C_BLUSH, C_STONE, C_SAND, C_BROWN
    global TEXT, PAGE_BG, PANEL_BG, SIDEBAR_BG, BAND_BG, CHART_MAIN, CHART_SECOND, GRID, LINE_COLORS, PIE_COLORS
    C_DARKEST, C_MAROON, C_TERRA, C_BLUSH, C_STONE, C_BROWN = dark, main, second, page, panel, accent
    C_MUTED = mix(dark, second, 0.45)         # softer text (sub-titles, table headers)
    C_SAND = mix(panel, dark, 0.2)            # thin lines
    TEXT, PAGE_BG, PANEL_BG, SIDEBAR_BG, BAND_BG = dark, page, panel, dark, main
    CHART_MAIN, CHART_SECOND, GRID = main, second, C_SAND
    LINE_COLORS = [main, second, accent, C_MUTED, dark]
    PIE_COLORS = [main, second, accent, C_MUTED, C_SAND, dark, page]


set_palette(*PRESETS["Earth (default)"])
FONT = "Arial, Helvetica, sans-serif"

MONTHS = [calendar.month_abbr[m] for m in range(1, 13)]
DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
NONE = "— none —"
TIME_NAMES = {"year", "month", "day", "quarter", "week", "weekday"}
AGE_EDGES = [0, 18, 25, 35, 45, 55, 65, 200]
AGE_LABELS = ["Under 18", "18–24", "25–34", "35–44", "45–54", "55–64", "65+"]
# KPIs that get a year-on-year arrow: money figures only
YOY_WORDS = ("cost", "cogs", "sales", "revenue", "profit")

# ====================================================================== STYLE
CSS = """
<style>
html, body, .stApp, [data-testid="stAppViewContainer"], button, input, textarea, select
    {font-family: Arial, Helvetica, sans-serif !important;}
.stApp {background:@PAGE@; color:@TEXT@;}
[data-testid="stHeader"] {background:transparent;}
.block-container {padding-top:2.2rem; padding-bottom:2rem; padding-left:2rem; padding-right:2rem; max-width:1800px;}

/* ---------- A: sidebar ---------- */
[data-testid="stSidebar"] {background:@SIDE@;}
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span,
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] summary, [data-testid="stSidebar"] li {color:@STONE@ !important;}
[data-testid="stSidebar"] [data-baseweb="select"] > div, [data-testid="stSidebar"] [data-baseweb="input"] > div,
[data-testid="stSidebar"] [data-baseweb="base-input"] {background:@STONE@ !important; border-color:@BROWN@ !important;}
[data-testid="stSidebar"] [data-baseweb="select"] *, [data-testid="stSidebar"] input
    {color:@TEXT@ !important; -webkit-text-fill-color:@TEXT@ !important;}
[data-testid="stSidebar"] [data-baseweb="select"] svg {fill:@TEXT@ !important;}
[data-testid="stSidebar"] [data-baseweb="select"] [data-baseweb="tag"] {background:@BROWN@ !important;}
[data-testid="stSidebar"] [data-baseweb="select"] [data-baseweb="tag"] *
    {color:@STONE@ !important; -webkit-text-fill-color:@STONE@ !important; fill:@STONE@ !important;}
[data-testid="stSidebar"] [data-testid="stExpander"] {border:1px solid @MUTED@; border-radius:8px; background:transparent;}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {background:@MAROON@ !important; border:1px dashed @TERRA@;}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] * {color:@STONE@ !important;}
[data-testid="stSidebar"] [data-testid="stFileUploaderFile"], [data-testid="stSidebar"] [data-testid="stFileUploaderFileData"],
[data-testid="stSidebar"] [data-testid="stFileChip"] {background:transparent !important;}
[data-testid="stSidebar"] [data-testid="stFileChip"] {border:1px solid @MUTED@;}
[data-testid="stSidebar"] hr {border-color:@MUTED@;}
[data-testid="stSidebarCollapseButton"] *, [data-testid="collapsedControl"] * {color:@STONE@ !important;}
[data-testid="stSidebarCollapsedControl"] * {color:@TEXT@ !important;}

/* newest Streamlit builds dropdowns on another component (role="group"), so style that one too */
[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"],
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [role="group"],
[data-testid="stSidebar"] [data-testid="stTextInput"] [role="group"]
    {background:@STONE@ !important; border:1px solid @BROWN@ !important;}
[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"] :is(input, span, div, p, svg),
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [role="group"] :is(input, span, div, p, svg),
[data-testid="stSidebar"] [data-testid="stTextInput"] [role="group"] :is(input, span, div, p)
    {color:@TEXT@ !important; -webkit-text-fill-color:@TEXT@ !important; fill:@TEXT@ !important;}

/* sidebar buttons: page navigation (primary = current page) */
[data-testid="stSidebar"] button[kind="secondary"], [data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]
    {background:@MUTED@; border:1px solid @BROWN@;}
[data-testid="stSidebar"] button[kind="secondary"] *, [data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] *
    {color:@STONE@ !important;}
[data-testid="stSidebar"] button[kind="primary"], [data-testid="stSidebar"] [data-testid="stBaseButton-primary"]
    {background:@BLUSH@; border:1px solid @BLUSH@;}
[data-testid="stSidebar"] button[kind="primary"] *, [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] *
    {color:@TEXT@ !important; font-weight:700;}
[data-testid="stSidebar"] button:disabled {opacity:.45;}

/* dropdown lists (rendered outside the sidebar) */
[data-baseweb="popover"] ul, [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] {background:@STONE@ !important;}
[data-baseweb="popover"] li, [data-baseweb="popover"] li * {color:@TEXT@ !important;}
[data-baseweb="popover"] li:hover {background:@BLUSH@ !important;}

/* ---------- main area ---------- */
@MAIN@ label, @MAIN@ [data-testid="stExpander"] summary, @MAIN@ [data-testid="stExpander"] summary *
    {color:@TEXT@ !important;}
@MAIN@ [data-testid="stExpander"] {background:@PANEL@ !important; border:1px solid @TERRA@ !important; border-radius:10px;}
[data-testid="stExpander"] details, [data-testid="stExpander"] summary {background:transparent !important;}
/* Panels (G-J) and the KPI band (D). Only the INNERMOST container that holds the marker is styled:
   older Streamlit also wraps the whole page and every column in a container, newer versions use another name. */
@W@:has(.m-panel):not(:has(@W@ .m-panel))
    {background:@PANEL@ !important; border:1px solid @TERRA@ !important; border-radius:10px !important;}
@W@:has(.m-band.bt-classic):not(:has(@W@ .m-band)) {background:@MAROON@ !important; border:none !important; border-radius:10px !important;}
@W@:has(.m-band.bt-banner):not(:has(@W@ .m-band))
    {background:@PANEL@ !important; border:1px solid @TERRA@ !important; border-radius:10px 30px 30px 10px !important;}
@W@:has(.m-band.bt-alt):not(:has(@W@ .m-band)) {background:@PANEL@ !important; border:1px solid @TERRA@ !important; border-radius:14px !important;}
.band-title {font-size:12px; letter-spacing:.06em; text-transform:uppercase; color:@BLUSH@; margin-bottom:6px;}
.band-title.bt-banner, .band-title.bt-alt {height:0; margin:0; padding:0; overflow:hidden; font-size:0; line-height:0;}
/* K: KPI cards. Icon on the left, text on the right. Three templates: t-classic, t-banner, t-alt */
.kpi {display:flex; align-items:center; gap:12px; text-align:left; background:@STONE@; border:1px solid @BLUSH@;
      border-radius:8px; padding:10px 12px; min-height:88px; margin-bottom:8px;}
.kpi .kbody {flex:1; min-width:0; text-align:center;}
.kpi .ico {width:46px; height:46px; flex:none; border-radius:50%; display:flex; align-items:center; justify-content:center;
           background:@BLUSH@; color:@MAROON@;}
.kpi .ico svg {width:26px; height:26px; fill:none; stroke:currentColor; stroke-width:1.8; stroke-linecap:round;
               stroke-linejoin:round; overflow:visible;}
.kpi .lbl {font-size:13px; font-weight:700; color:@TEXT@;}
.kpi .val {font-size:22px; font-weight:700; color:@TEXT@; margin-top:2px; word-break:break-word;}
.kpi .sub {font-size:11px; color:@MUTED@;}
.kpi .dlt {font-size:12px; font-weight:700; margin-top:2px;}
.kpi .dlt.good {color:#2E7D32;} .kpi .dlt.bad {color:#B3261E;} .kpi .dlt.flat {color:@MUTED@;}
/* template 2: banner strip (name block + open strip of KPIs with ringed icons) */
.kpi.t-banner {background:transparent; border:none; border-radius:0; padding:6px 4px;}
.kpi.t-banner .ico {background:transparent; color:@TEXT@; border-left:3px solid @MAROON@;}
.kpi.t-banner .lbl {color:@MUTED@;}
.bn-name {background:@MAROON@; color:@STONE@; font-weight:700; font-size:20px; text-transform:uppercase; line-height:1.2;
          padding:16px 18px; min-height:70px; display:flex; align-items:center; border-radius:8px 0 0 8px;
          margin-bottom:8px; word-break:break-word;}
/* template 3: alternating light / dark cards with a round icon badge */
.kpi.t-alt {border-radius:16px; border:none; box-shadow:0 1px 4px rgba(0,0,0,.18);}
.kpi.t-alt.light {background:#FFFFFF;}
.kpi.t-alt.light .ico {background:@MAROON@; color:#FFFFFF;}
.kpi.t-alt.dark {background:@MAROON@;}
.kpi.t-alt.dark .ico {background:#FFFFFF; color:@MAROON@;}
.kpi.t-alt.dark .lbl, .kpi.t-alt.dark .val {color:#FFFFFF;} .kpi.t-alt.dark .sub {color:@BLUSH@;}
.kpi.t-alt.dark .dlt.good {color:#8EE59B;} .kpi.t-alt.dark .dlt.bad {color:#FF9C94;} .kpi.t-alt.dark .dlt.flat {color:@BLUSH@;}
/* leader cards under the KPI strip (banner template) */
.lead {background:@STONE@; border-left:4px solid @MAROON@; border-radius:8px; padding:8px 14px; margin:4px 0 8px 0;}
.lead .ll {font-size:12px; font-weight:700; color:@MUTED@;}
.lead .lv {font-size:17px; font-weight:700; color:@TEXT@; word-break:break-word;}
/* animated icons (switched off for people who prefer reduced motion, and when printing) */
@keyframes kfloat {0%,100% {transform:translateY(0);} 50% {transform:translateY(-3px);}}
@keyframes kpulse {0%,100% {transform:scale(1);} 50% {transform:scale(1.14);}}
@keyframes kswing {0%,100% {transform:rotate(-9deg);} 50% {transform:rotate(9deg);}}
@keyframes kslide {0%,100% {transform:translateX(-2px);} 50% {transform:translateX(3px);}}
@keyframes kdraw  {0% {stroke-dasharray:40; stroke-dashoffset:40;} 55%,100% {stroke-dasharray:40; stroke-dashoffset:0;}}
.kpi .ico svg {animation:kfloat 3s ease-in-out infinite; transform-origin:50% 50%;}
.kpi .ico.a-pulse svg {animation:kpulse 2.2s ease-in-out infinite;}
.kpi .ico.a-swing svg {animation:kswing 2.4s ease-in-out infinite;}
.kpi .ico.a-slide svg {animation:kslide 2s ease-in-out infinite;}
.kpi .ico.a-draw svg .dr {animation:kdraw 2.6s ease-in-out infinite;}
@media (prefers-reduced-motion: reduce) {.kpi .ico svg, .kpi .ico svg .dr {animation:none !important;}}
/* B, C: header */
.hdr {display:flex; align-items:center; gap:16px; margin-bottom:14px;}
.logo-box {width:200px; height:116px; flex:none; background:transparent; border:none;
           display:flex; align-items:center; justify-content:flex-start; color:@MUTED@; font-size:13px; overflow:hidden;}
.logo-box img {max-width:100%; max-height:100%; object-fit:contain;}
.co-name {font-size:26px; font-weight:700; color:@TEXT@; line-height:1.2;}
.co-head {font-size:16px; font-weight:600; color:@MAROON@;}
/* panels G-J */
.ptitle {font-size:15px; font-weight:700; color:@TEXT@;}
.psub {font-size:12px; color:@MUTED@; margin-bottom:4px; line-height:20px; min-height:20px;}
.psub b {color:@MAROON@; font-size:13px;}
.dtw {overflow-x:auto;}   /* a wide table scrolls inside its panel instead of spilling out of it */
table.dt {width:100%; border-collapse:collapse; font-size:12px; margin-top:6px;}
table.dt td, table.dt th {white-space:nowrap;}
table.dt th {text-align:left; color:@MUTED@; font-weight:600; border-bottom:1px solid @SAND@; padding:6px 6px;}
table.dt td {padding:6px 6px; border-bottom:1px solid @SAND@; color:@TEXT@;}
table.dt th.num, table.dt td.num {text-align:right;}
table.dt tbody tr:first-child td {font-weight:700;}
/* main-area buttons (controls toggle, page buttons when the side panel is closed) */
@MAIN@ button[kind="secondary"], @MAIN@ [data-testid="stBaseButton-secondary"]
    {background:@MAROON@; border:1px solid @BROWN@; border-radius:8px;}
@MAIN@ button[kind="secondary"] *, @MAIN@ [data-testid="stBaseButton-secondary"] * {color:@STONE@ !important;}
@MAIN@ button[kind="primary"], @MAIN@ [data-testid="stBaseButton-primary"] {background:@BROWN@; border:1px solid @BROWN@; border-radius:8px;}
@MAIN@ button[kind="primary"] *, @MAIN@ [data-testid="stBaseButton-primary"] * {color:@STONE@ !important; font-weight:700;}
/* the dashboard-controls button replaces the small built-in arrow on wide screens */
@media (min-width: 900px) {
  [data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"]
      {display:none !important;}
}
@page {size: A4 landscape; margin: 8mm;}
</style>
"""
_W = ':is([data-testid="stVerticalBlockBorderWrapper"], [data-testid="stLayoutWrapper"])'
_MAIN = ':is([data-testid="stAppViewBlockContainer"], [data-testid="stMainBlockContainer"])'

# Print / PDF: the same rules apply when the page is printed and when "pdf-mode" is switched on by the download button
# (pdf-mode lets the charts re-draw at A4 width before the print window opens).
_PRINT_HIDE = ['[data-testid="stSidebar"]', '[data-testid="stSidebarCollapsedControl"]', '[data-testid="collapsedControl"]',
               '[data-testid="stHeader"]', '[data-testid="stToolbar"]', '[data-testid="stDecoration"]',
               '[data-testid="stExpander"]', '[data-testid="stDownloadButton"]', 'iframe',
               '[data-testid="stHorizontalBlock"]:has([data-testid="stButton"])', 'footer']
_PRINT_FLOW = ['html', 'body', '#root', '.stApp', '[data-testid="stAppViewContainer"]', '[data-testid="stMain"]',
               'section.main', '[data-testid="stMainBlockContainer"]', '[data-testid="stAppViewBlockContainer"]']
_PRINT_RULES = [(_PRINT_HIDE, "display:none !important"),
                (_PRINT_FLOW, "height:auto !important; min-height:0 !important; overflow:visible !important; "
                              "position:static !important"),
                (['.block-container', '[data-testid="stMainBlockContainer"]', '[data-testid="stAppViewBlockContainer"]'],
                 "max-width:none !important; padding:0 !important; margin:0 !important"),
                (['*'], "-webkit-print-color-adjust:exact; print-color-adjust:exact; animation:none !important"),
                ([_W], "break-inside:avoid; page-break-inside:avoid"),
                # keep the columns side by side (Streamlit stacks them when it thinks the screen is narrow)
                (['[data-testid="stHorizontalBlock"]'], "display:flex !important; flex-direction:row !important; flex-wrap:nowrap !important"),
                (['[data-testid="stColumn"]', '[data-testid="column"]'], "min-width:0 !important")]
PDF_WIDTH = 1062        # px: width of an A4 landscape page minus 8 mm margins at 96 dpi


def render_css(controls_open=True):
    css = CSS.replace("@W@", _W).replace("@MAIN@", _MAIN)
    for k, v in {"PAGE": PAGE_BG, "TEXT": TEXT, "SIDE": SIDEBAR_BG, "STONE": C_STONE, "BROWN": C_BROWN,
                 "MAROON": C_MAROON, "TERRA": C_TERRA, "MUTED": C_MUTED, "BLUSH": C_BLUSH,
                 "SAND": C_SAND, "PANEL": PANEL_BG}.items():
        css = css.replace(f"@{k}@", v)
    rules = ""
    for sels, decl in _PRINT_RULES:
        rules += ", ".join(f"body.pdf-mode {x}" for x in sels) + " {" + decl + ";}\n"
    rules += (f"body.pdf-mode .block-container, body.pdf-mode [data-testid='stMainBlockContainer'] "
              f"{{width:{PDF_WIDTH}px !important; max-width:{PDF_WIDTH}px !important;}}\n")
    media = "@media print {\n" + "".join(", ".join(sels) + " {" + decl + ";}\n" for sels, decl in _PRINT_RULES) + "}\n"
    css = css.replace("</style>", rules + media + "</style>")
    if not controls_open:       # dashboard controls closed: hide the whole side panel
        css = css.replace("</style>", '[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], '
                                      '[data-testid="collapsedControl"] {display:none !important;}\n</style>')
    st.markdown(css, unsafe_allow_html=True)


# ====================================================================== VERSION-SAFE CALLS
# Older Streamlit has no width="stretch"; passing it to st.plotly_chart is silently ignored, so charts
# keep a fixed width and overlap each other. We check what this Streamlit supports instead of guessing.
def _accepts(fn, name):
    try:
        return name in inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False


PLOT_STRETCH = _accepts(st.plotly_chart, "width")
BTN_STRETCH = _accepts(st.button, "width")


def show(fig):
    cfg = {"displayModeBar": False}
    if PLOT_STRETCH:
        st.plotly_chart(fig, width="stretch", theme=None, config=cfg)
    else:
        st.plotly_chart(fig, use_container_width=True, theme=None, config=cfg)


# ====================================================================== HELPERS
def esc(x):
    """Escape text that comes from the user's file before it goes into HTML."""
    return html.escape(str(x))


def fmt(n, cur=""):
    if pd.isna(n):
        return "n/a"
    for limit, suffix in [(1e9, "B"), (1e6, "M"), (1e3, "K")]:
        if abs(n) >= limit:
            return f"{cur}{n/limit:,.2f}{suffix}"
    return f"{cur}{n:,.0f}" if abs(n) >= 100 else f"{cur}{n:,.2f}"


def guess(cols, keys, exact=False):
    """Suggest a column for a role: first keyword (in priority order) found in a column name.
    exact=True needs the whole name to match (used for 'age', which would also match 'package')."""
    for k in keys:
        for c in cols:
            name = c.lower().replace(" ", "").replace("_", "")
            if (name == k) if exact else (k in name):
                return c
    return None


@st.cache_data(show_spinner="Reading file...")
def read_file(name, data):
    buf = io.BytesIO(data)
    if name.lower().endswith(".csv"):
        try:
            return pd.read_csv(buf)
        except UnicodeDecodeError:
            buf.seek(0)
            return pd.read_csv(buf, encoding="latin-1")
    return pd.read_excel(buf)


def to_num(series):
    """Read a column as numbers: works for real numbers and for text such as '₦1,200'. Unreadable values become empty."""
    if pd.api.types.is_numeric_dtype(series):
        return series
    return pd.to_numeric(series.astype(str).str.replace(r"[₦$€£,\s]|NGN|USD", "", regex=True), errors="coerce")


PHONE_WORDS = {"phone", "mobile", "tel", "telephone", "cell", "whatsapp", "zip", "postal", "postcode",
               "bvn", "nin", "barcode", "sku", "gtin", "upc"}
ID_ENDINGS = {"no", "num", "number", "id", "code", "ref", "reference", "nr"}


def is_identifier(name, vals):
    """True for columns that are labels, not quantities: phone numbers, account / invoice numbers, codes, IDs.
    They must never be summed or offered as a KPI. `vals` = the non-empty values of the column."""
    words = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(name)).lower()
    words = [w for w in re.split(r"[^a-z0-9]+", words) if w]
    if not words or vals.empty:
        return False
    if any(w in PHONE_WORDS for w in words) or (len(words) > 1 or words[0] == "id") and words[-1] in ID_ENDINGS:
        return True
    # by value: 10-15 digit whole numbers (phone, account, card numbers) are never money in an SME file
    digits = vals.astype(str).str.replace(r"[\s\-\(\)\+\.]|\.0$", "", regex=True)
    return bool(digits.str.fullmatch(r"\d{10,15}").mean() >= 0.9)


@st.cache_data(show_spinner="Cleaning data...")
def clean(df):
    """Generic cleaning that works on any table. Returns (clean_df, log)."""
    log = []
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    n0 = len(df)

    df = df.dropna(how="all").dropna(axis=1, how="all")
    if n0 - len(df):
        log.append(f"Removed {n0 - len(df)} completely empty rows")

    dups = int(df.duplicated().sum())
    if dups:
        df = df.drop_duplicates()
        log.append(f"Removed {dups} duplicate rows")

    text_cols = [c for c in df.columns if df[c].dtype == object or pd.api.types.is_string_dtype(df[c])]
    for c in text_cols:
        vals = df[c].dropna()
        if vals.empty or not vals.map(type).eq(str).all():
            continue
        df[c] = df[c].str.strip()
        if is_identifier(c, df[c].dropna()):
            log.append(f"Kept '{c}' as text (phone / ID / code, not an amount)")
            continue
        # text that is really a number, e.g. "₦1,200". Dates, IDs and codes with leading zeros stay text.
        stripped = df[c].str.replace(r"[₦$€£,\s]|NGN|USD", "", regex=True)
        conv = pd.to_numeric(stripped, errors="coerce")
        has_leading_zero = stripped.str.match(r"^0\d").fillna(False).any()
        if not has_leading_zero and conv.notna().sum() >= 0.8 * df[c].notna().sum():
            df[c] = conv
            log.append(f"Converted '{c}' from text to numbers")

    # numbers that are really labels (Excel stores a phone number as a number): turn them back into text
    for c in df.columns:
        if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c]):
            vals = df[c].dropna()
            if len(vals) and (vals % 1 == 0).all() and is_identifier(c, vals):
                df[c] = df[c].map(lambda v: str(int(v)) if pd.notna(v) else np.nan)
                log.append(f"Treated '{c}' as text (phone / ID / code, not an amount)")

    df = df.reset_index(drop=True)
    log.append(f"Final size: {len(df):,} rows x {df.shape[1]} columns")
    return df, log


ICONS = {   # simple line icons (24 x 24). Class "dr" marks the part that draws itself in the animation.
    "money": '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="3"/><path d="M6 9v.01M18 15v.01"/>',
    "cost": '<path d="M20.6 13.4l-7.2 7.2a2 2 0 01-2.8 0L3 13V3h10l7.6 7.6a2 2 0 010 2.8z"/><circle cx="7.5" cy="7.5" r="1.4"/>',
    "profit": '<path class="dr" d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "margin": '<circle cx="7" cy="7" r="2.6"/><circle cx="17" cy="17" r="2.6"/><path d="M19 5L5 19"/>',
    "cart": '<path d="M3 4h2l2.4 10.2a1 1 0 001 .8h8.7a1 1 0 001-.8L20 8H6"/><circle cx="9" cy="19" r="1.5"/><circle cx="17" cy="19" r="1.5"/>',
    "people": '<circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-3.5 3-6 7-6s7 2.5 7 6"/><circle cx="17.5" cy="9" r="2.5"/><path d="M17.5 14c3 0 4.5 2 4.5 5"/>',
    "box": '<path d="M21 8l-9-5-9 5v8l9 5 9-5V8z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
    "age": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "stack": '<path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/>',
    "bars": '<path d="M4 20V11M10 20V4M16 20v-7M22 20H2"/>',
}
ICON_ANIM = {"money": "a-pulse", "cost": "a-swing", "profit": "a-draw", "margin": "a-pulse", "cart": "a-slide",
             "people": "", "box": "", "age": "a-pulse", "stack": "", "bars": "a-pulse"}


def icon_for(label):
    """Pick an icon from the KPI's name."""
    n = label.lower()
    if re.search(r"\bage\b", n):
        return "age"
    for words, name in ((("customer", "client"), "people"), (("product", "item"), "box"),
                        (("transaction", "order"), "cart"), (("margin",), "margin"), (("cost", "cogs", "expense"), "cost"),
                        (("profit",), "profit"), (("quantity", "units", "qty", "volume"), "stack"),
                        (("revenue", "sales", "amount", "income", "turnover"), "money")):
        if any(w in n for w in words):
            return name
    return "bars"


def kpi_card(label, value, sub="", delta=None, idx=0):
    """delta = (text, css_class) from period_delta(): a green/red arrow line under the value."""
    s = f"<div class='sub'>{esc(sub)}</div>" if sub else ""
    if delta:
        s += f"<div class='dlt {delta[1]}'>{esc(delta[0])}</div>"
    ic = icon_for(label)
    variant = (" dark" if idx % 2 else " light") if KPI_TPL == "alt" else ""
    return (f"<div class='kpi t-{KPI_TPL}{variant}'><div class='ico {ICON_ANIM[ic]}'>"
            f"<svg viewBox='0 0 24 24'>{ICONS[ic]}</svg></div>"
            f"<div class='kbody'><div class='lbl'>{esc(label)}</div><div class='val'>{esc(value)}</div>{s}</div></div>")


def short(name, limit=20):
    """Long names: first word + ... + last 3 characters (e.g. 'Organic Whole Wheat Bread' -> 'Organic…ead')."""
    s = str(name)
    if len(s) <= limit:
        return s
    return f"{s.split()[0][:limit - 4]}…{s[-3:]}"


def short_unique(names):
    """short() for a list; if two different names shorten to the same text, number them so charts keep both."""
    seen, out = {}, []
    for n in names:
        t = short(n)
        seen[t] = seen.get(t, 0) + 1
        out.append(t if seen[t] == 1 else f"{t} ({seen[t]})")
    return out


KPI_TEMPLATES = {"classic": "Classic strip", "banner": "Banner strip + leaders", "alt": "Alternating cards"}
KPI_TPL = "classic"


def kpi_band(cards, per_row=5):
    """D: the KPI band. `cards` = list of (label, value, sub, delta). Any number of cards works."""
    with st.container(border=True):
        st.markdown(f"<div class='m-band band-title bt-{KPI_TPL}'>Key performance indicators</div>",
                    unsafe_allow_html=True)
        for start in range(0, len(cards), per_row):
            if KPI_TPL == "banner" and start == 0:          # company name block, then the KPIs
                cols = st.columns([1.5] + [1] * per_row)
                with cols[0]:
                    st.markdown(f"<div class='bn-name'>{esc(company)}</div>", unsafe_allow_html=True)
                cols = cols[1:]
            else:
                cols = st.columns(per_row)
            for i, (col, card) in enumerate(zip(cols, cards[start:start + per_row])):
                with col:
                    st.markdown(kpi_card(*card, idx=start + i), unsafe_allow_html=True)


def leader_row(items):
    """Banner template: 'top product / location / customer / age group' cards under the KPI strip."""
    items = [(a, b) for a, b in items if b]
    if not items:
        return
    for col, (label, value) in zip(st.columns(len(items)), items):
        with col:
            st.markdown(f"<div class='lead'><div class='ll'>{esc(label)}</div><div class='lv'>{esc(value)}</div></div>",
                        unsafe_allow_html=True)


def ptitle(title, sub=""):
    """Panel heading. `sub` is trusted HTML: escape anything that comes from the data before passing it."""
    s = f"<div class='ptitle m-panel'>{esc(title)}</div>"      # m-panel marks this container as a panel
    if sub:
        s += f"<div class='psub'>{sub}</div>"
    st.markdown(s, unsafe_allow_html=True)


def note(text):
    st.markdown(f"<div class='psub'>{esc(text)}</div>", unsafe_allow_html=True)


def tidy(fig, height=290, legend=False):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=18, b=34),     # b: room for the month / day / quarter labels
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color=TEXT), showlegend=legend,
        xaxis_title=None, yaxis_title=None, bargap=0.5,
        hoverlabel=dict(font=dict(family=FONT, color=TEXT), bgcolor=C_STONE, bordercolor=C_BROWN),
    )
    if legend:
        fig.update_layout(legend=dict(orientation="h", y=-0.18, font=dict(color=TEXT, size=12)))
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=C_SAND, tickfont=dict(color=TEXT, size=12), automargin=True)
    fig.update_yaxes(showgrid=False, zeroline=False, showticklabels=False)      # no gridlines anywhere
    return fig


def span(vals):
    """Axis range with head-room so the data labels are never cut off."""
    vals = [v for v in vals if pd.notna(v)]
    hi, lo = max(vals + [0]), min(vals + [0])
    pad = (hi - lo) * 0.2 or 1
    return [lo - (pad if lo < 0 else 0), hi + pad]


def vbar(labels, values, colors, texts=None, height=290):
    texts = texts or [fmt(v, mcur) for v in values]
    fig = go.Figure(go.Bar(x=labels, y=values, marker_color=colors, text=texts, textposition="outside",
                           cliponaxis=False, textfont=dict(color=TEXT, size=11),
                           hovertemplate="%{x}: %{text}<extra></extra>"))
    tidy(fig, height).update_yaxes(range=span(list(values)))
    return fig


def hbar(labels, values, height=None, full=None):
    """Ranked horizontal bars: biggest on top, leader highlighted."""
    n = len(labels)
    colors = [CHART_MAIN] + [CHART_SECOND] * (n - 1)
    # trailing spaces keep the names from touching the bars
    fig = go.Figure(go.Bar(x=values, y=[str(x) + "   " for x in labels], orientation="h", marker_color=colors,
                           text=[fmt(v, mcur) for v in values], textposition="outside", cliponaxis=False,
                           customdata=[str(x) for x in (full if full is not None else labels)],
                           textfont=dict(color=TEXT, size=11), hovertemplate="%{customdata}: %{text}<extra></extra>"))
    tidy(fig, height or max(250, 34 * n + 30))
    fig.update_layout(bargap=0.6 if n <= 4 else 0.3)     # few bars: keep them slim, not huge
    fig.update_xaxes(visible=False, range=span(list(values)))
    fig.update_yaxes(autorange="reversed", showgrid=False, showticklabels=True, tickfont=dict(color=TEXT, size=12),
                     automargin=True)      # automargin makes room for long names, so they are never cut off
    fig.update_layout(margin=dict(l=8, r=40, t=8, b=8))
    return fig


def table_html(t, first_label, min_h=0):
    """min_h keeps two tables side by side the same height, so the panels line up."""
    heads = [first_label] + list(t.columns)
    head = "".join(f"<th class='{'num' if i else ''}'>{esc(h)}</th>" for i, h in enumerate(heads))
    body = ""
    for name, r in t.iterrows():
        cells = f"<td>{esc(name)}</td>"
        for c in t.columns:
            v = r[c]
            if c == "Margin":
                s = f"{v:.1%}" if pd.notna(v) and np.isfinite(v) else "–"
            elif c in ("Orders", "Customers"):
                s = f"{int(v):,}"
            elif c == "Avg age":
                s = f"{v:.1f}" if pd.notna(v) else "–"
            else:
                s = fmt(v, currency)
            cells += f"<td class='num'>{s}</td>"
        body += f"<tr>{cells}</tr>"
    return (f"<div class='dtw' style='min-height:{int(min_h)}px'><table class='dt'><thead><tr>{head}</tr></thead>"
            f"<tbody>{body}</tbody></table></div>")


# ====================================================================== SIDEBAR (A): upload + branding
with st.sidebar:
    st.markdown("### Dashboard controls")
    st.markdown("**1. Upload your data**")
    up = st.file_uploader("CSV or Excel file", type=["csv", "xlsx", "xls"])
    with st.expander("Company branding", expanded=False):
        company = st.text_input("Company name", value="Your Company Name")
        logo_file = st.file_uploader("Company logo (PNG or JPG)", type=["png", "jpg", "jpeg"])
    with st.expander("Colours & KPI style", expanded=False):
        preset = st.selectbox("Colour palette", list(PRESETS), key="preset")
        st.caption("Fine-tune any colour (tip: build a palette at color.adobe.com and paste its hex codes):")
        chosen = [st.color_picker(lab, value=hexv, key=f"cp_{preset}_{i}")
                  for i, (lab, hexv) in enumerate(zip(ROLE_LABELS, PRESETS[preset]))]
        tpl_name = st.selectbox("KPI card style", list(KPI_TEMPLATES.values()), key="kpi_tpl")
    nav_box = st.container()        # page buttons are placed here once the data is loaded
    slicer_box = st.container()     # slicers go here (right under the buttons) once the data is loaded

# ---- apply the chosen colours and KPI style, then inject the CSS (before anything is drawn)
set_palette(*chosen)
KPI_TPL = {v: k for k, v in KPI_TEMPLATES.items()}[tpl_name]
SS = st.session_state
if "ctrl_open" not in SS:
    SS["ctrl_open"] = True
render_css(SS["ctrl_open"])
_low = []
if contrast(C_DARKEST, C_STONE) < 4.5:
    _low.append("text on panels")
if contrast(C_STONE, C_DARKEST) < 4.5:
    _low.append("side panel text")
if _low:
    st.sidebar.warning("Low contrast: " + " and ".join(_low) + ". Pick a darker 'Sidebar & text' or lighter 'Panel background'.")

# ---- logo for box B
logo_html = "LOGO"
if logo_file is not None:
    _data = logo_file.getvalue()
    if len(_data) <= 2_000_000:
        _mime = "image/png" if logo_file.name.lower().endswith("png") else "image/jpeg"
        logo_html = f"<img src='data:{_mime};base64,{base64.b64encode(_data).decode()}' alt='logo'>"
    else:
        st.sidebar.warning("Logo is larger than 2 MB, so it was not used.")


def toggle_controls():
    SS["ctrl_open"] = not SS["ctrl_open"]


def pdf_button():
    """Opens the browser's print window for the dashboard area, preset to A4 landscape (choose 'Save as PDF')."""
    btn = (f"<html><body style='margin:0;background:transparent'><button id='b' style=\"font:600 14px Arial;width:100%;"
           f"height:38px;border-radius:8px;border:1px solid {C_BROWN};background:{C_MAROON};color:{C_STONE};"
           "cursor:pointer\">&#11015; Download dashboard (A4 PDF)</button><script>"
           "document.getElementById('b').onclick=function(){try{var P=window.parent,D=P.document;"
           "D.body.classList.add('pdf-mode');P.dispatchEvent(new Event('resize'));"
           "setTimeout(function(){P.dispatchEvent(new Event('resize'));},600);"
           "var done=function(){D.body.classList.remove('pdf-mode');P.dispatchEvent(new Event('resize'));"
           "P.removeEventListener('afterprint',done);};P.addEventListener('afterprint',done);"
           "setTimeout(function(){P.focus();P.print();},1700);}catch(e){alert('Press Ctrl+P (Cmd+P on Mac) to print.');}};"
           "</script></body></html>")
    if hasattr(st, "iframe"):            # newest Streamlit replaced components.html with st.iframe
        st.iframe(btn, height=42)
    else:
        components.html(btn, height=42)


def header(heading, nav=False, pdf=False):
    """Top bar (controls button, PDF button, and page buttons while the side panel is closed), then B (logo) and C."""
    is_open = SS["ctrl_open"]
    show_nav = nav and not is_open
    widths = [1.3, 1.8, 1.6, 2.5, 1.8, 2] if show_nav else [1.3, 1.8, 6]
    cols = st.columns(widths)
    kw = {"width": "stretch"} if BTN_STRETCH else {"use_container_width": True}
    with cols[0]:
        st.button("☰ Show controls" if not is_open else "✕ Hide controls", key="ctrl_toggle", on_click=toggle_controls,
                  help="Open or close the side panel (upload, slicers, settings)", **kw)
    if pdf:
        with cols[1]:
            pdf_button()
    if show_nav:
        for col, (label, key, ok) in zip(cols[2:5], NAV_ITEMS):
            with col:
                nav_button(label, key, disabled=not ok, prefix="top")
    st.markdown(
        f"<div class='hdr'><div class='logo-box'>{logo_html}</div>"
        f"<div><div class='co-name'>{esc(company)}</div><div class='co-head'>{esc(heading)}</div></div></div>",
        unsafe_allow_html=True)


if up is None:
    header("Business Performance")
    st.info("Upload a CSV or Excel file in the side panel to begin. You will then tell the app which columns "
            "are your revenue, cost, date, product and so on.")
    st.stop()

raw = read_file(up.name, up.getvalue())
df, clean_log = clean(raw)

# ---- calculations: new columns made from existing ones (revenue = price x quantity, profit = revenue - cost, ...)
OPS = {"×": lambda a, b: a * b, "÷": lambda a, b: a / b, "+": lambda a, b: a + b, "−": lambda a, b: a - b}
NUMBER = "— a fixed number —"
if SS.get("calc_for") != up.name:           # a new file starts with no calculations
    SS["calc_for"], SS["calcs"], SS["calc_msg"] = up.name, [], ""


def add_calc():
    name = SS.get("calc_name", "").strip()
    cols_now = list(df.columns) + [c["name"] for c in SS["calcs"]]
    if not name:
        SS["calc_msg"] = "Give the new figure a name, e.g. Revenue."
    elif name in cols_now:
        SS["calc_msg"] = f"'{name}' already exists. Choose another name."
    else:
        SS["calcs"].append({"name": name, "a": SS["calc_a"], "op": SS["calc_op"], "b": SS["calc_b"],
                            "num": float(SS.get("calc_num", 0.0)), "money": bool(SS.get("calc_money", True))})
        SS["calc_msg"] = ""
        SS["calc_name"] = ""


def remove_calc(i):
    SS["calcs"].pop(i)


def apply_calcs(frame, calcs):
    out = frame.copy()
    for c in calcs:
        if c["a"] not in out.columns or (c["b"] != NUMBER and c["b"] not in out.columns):
            continue
        b = c["num"] if c["b"] == NUMBER else to_num(out[c["b"]])
        with np.errstate(divide="ignore", invalid="ignore"):
            out[c["name"]] = OPS[c["op"]](to_num(out[c["a"]]), b)
        out[c["name"]] = out[c["name"]].replace([np.inf, -np.inf], np.nan)
    return out


with st.sidebar:
    with st.expander("Calculations (make revenue, profit, ...)", expanded=False):
        st.caption("Build a new figure from two columns, then use it as Revenue, Cost or Profit below, or as a KPI.")
        _numeric = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])] + [c["name"] for c in SS["calcs"]]
        _all = list(df.columns) + [c["name"] for c in SS["calcs"]]
        st.text_input("Name of the new figure", key="calc_name", placeholder="e.g. Revenue")
        if _numeric:
            st.selectbox("First column", _numeric, key="calc_a")
            st.selectbox("Operation", list(OPS), key="calc_op")
            st.selectbox("Second column", [NUMBER] + _all, key="calc_b")
            if SS.get("calc_b") == NUMBER:
                st.number_input("Number", key="calc_num", value=1.0)
            st.checkbox("Money figure (shows the currency and year-on-year change)", value=True, key="calc_money")
            st.button("Add calculation", on_click=add_calc, key="calc_add")
        else:
            st.info("This file has no numeric columns to calculate with.")
        if SS.get("calc_msg"):
            st.warning(SS["calc_msg"])
        for i, c in enumerate(SS["calcs"]):
            r1, r2 = st.columns([5, 1])
            r1.markdown(f"**{esc(c['name'])}** = {esc(c['a'])} {c['op']} "
                        f"{'a number' if c['b'] == NUMBER else esc(c['b'])}")
            r2.button("✕", key=f"calc_rm_{i}", on_click=remove_calc, args=(i,), help="Remove")

df = apply_calcs(df, SS["calcs"])
calc_money = {c["name"] for c in SS["calcs"] if c["money"]}
all_cols = list(df.columns)
num_cols = [c for c in df.select_dtypes("number").columns if c.lower() not in TIME_NAMES]
if not num_cols:
    header("Business Performance")
    st.error("No numeric columns found. The dashboard needs at least one numeric column (e.g. sales amount).")
    st.stop()


# ====================================================================== SIDEBAR: mapping, KPIs, slicers
def pick(label, options, keys, help_=None, avoid=(), exact=False, guess_from=None):
    """Every dropdown lists ALL columns. Auto-detection only looks in guess_from (default: the same list)."""
    pool = options if guess_from is None else guess_from
    g = guess([o for o in pool if o not in avoid], keys, exact)
    opts = [NONE] + options
    choice = st.selectbox(label, opts, index=opts.index(g) if g else 0, help=help_)
    return None if choice == NONE else choice


CALC_REV = "— calculate: unit price × quantity —"
REV_CALC, COST_CALC = "Revenue (calculated)", "Cost (calculated)"

with st.sidebar:
    with st.expander("Map your columns (auto-detected)", expanded=False):
        price = pick("Unit price (optional)", all_cols, ["unitprice", "sellingprice", "price", "rate"],
                     guess_from=num_cols,
                     help_="With a quantity, this lets the app calculate revenue when there is no revenue column.")
        qty = pick("Quantity (optional)", all_cols, ["unitssold", "quantity", "qty", "units", "volume"],
                   guess_from=[c for c in num_cols if c != price])
        ucost = pick("Unit cost (optional)", all_cols, ["unitcost", "costprice", "costperunit", "purchaseprice"],
                     guess_from=[c for c in num_cols if c not in (price, qty)],
                     help_="With a quantity, this lets the app calculate total cost when there is no cost column.")
        can_calc = bool(price and qty)
        rev_opts = ([CALC_REV] if can_calc else []) + all_cols
        rev_guess = guess([c for c in num_cols if c not in (price, qty, ucost)],
                          ["revenue", "totalsales", "sales", "amount", "turnover", "income", "total"])
        rev_choice = st.selectbox("Revenue / Sales amount (required)", rev_opts,
                                  index=rev_opts.index(rev_guess or (CALC_REV if can_calc else num_cols[0])))
        rev_calc = rev_choice == CALC_REV
        rev = REV_CALC if rev_calc else rev_choice
        if rev_calc:
            st.caption("Revenue = unit price × quantity")
        cost_pool = [c for c in num_cols if c != rev]
        cost = pick("Cost (optional)", all_cols, ["cogs", "totalcost", "cost", "expense"],
                    help_="Use the TOTAL cost of each row, not the cost per unit.", guess_from=cost_pool,
                    avoid=[c for c in cost_pool if c == ucost or "unit" in c.lower() or "price" in c.lower()])
        cost_calc = cost is None and bool(ucost and qty)
        if cost_calc:
            cost = COST_CALC
            st.caption("No cost column chosen: Cost = unit cost × quantity")
        profit = pick("Profit (optional)", all_cols, ["profit"], guess_from=[c for c in num_cols if c not in (rev, cost)],
                      help_="If empty and Cost is chosen, profit is calculated as Revenue minus Cost.")
        date_col = pick("Date (optional)", all_cols, ["date", "time", "day"])
        prod = pick("Product / Item (optional)", all_cols, ["productname", "product", "item", "sku", "description"])
        cust = pick("Customer name (optional)", all_cols,
                    ["customername", "clientname", "fullname", "customertype", "segment", "customer", "client"],
                    help_="Top customers are ranked by this column, so a name is better than an ID.")
        cust_id = pick("Customer ID (to count customers)", all_cols,
                       ["customerid", "custid", "clientid", "customerno", "customercode", "memberid"],
                       help_="The number of different values here is the total number of customers.")
        age = pick("Customer age (optional)", all_cols, ["age", "customerage", "custage"], exact=True,
                   guess_from=num_cols,
                   help_="Used for the average customer age and age groups.")
        gender = pick("Gender (optional)", all_cols, ["gender", "sex"], exact=True)
        cust_cat = pick("Customer category (optional)", all_cols,
                        ["customercategory", "customertype", "customersegment", "segment", "tier", "membership"],
                        avoid=[cust] if cust else (), help_="Any grouping of customers, e.g. Retail / Wholesale.")
        pcat = pick("Product category (optional)", all_cols, ["productcategory", "category", "department"],
                    avoid=[c for c in all_cols if "customer" in c.lower()])
        loc = pick("Location (optional)", all_cols, ["location", "city", "region", "branch", "store", "state", "area"])
        currency = st.text_input("Currency symbol", value="₦")

# ---- working table d (helper columns start with an underscore)
d = df.copy()
for _role, _c in (("Unit price", price), ("Quantity", qty), ("Unit cost", ucost), ("Revenue", rev), ("Cost", cost),
                  ("Profit", profit), ("Customer age", age)):
    # a column chosen for a number role may be stored as text (e.g. "₦1,200"): read it as numbers, or say it can't be
    if _c and _c in d.columns and not pd.api.types.is_numeric_dtype(d[_c]):
        _num = to_num(d[_c])
        if _num.notna().mean() < 0.5:
            header("Business Performance")
            st.error(f"'{_c}' was chosen as {_role}, but only {_num.notna().mean():.0%} of its values are numbers. "
                     "Pick another column in 'Map your columns'.")
            st.stop()
        d[_c] = _num
if rev_calc:
    d[REV_CALC] = d[price] * d[qty]
if cost_calc:
    d[COST_CALC] = d[ucost] * d[qty]
profit_col = profit
if profit_col is None and cost:
    profit_col = "Profit (calculated)"
    d[profit_col] = d[rev] - d[cost]

has_date = False
if date_col:
    # dayfirst=True: 05/03/2022 means 5 March. ISO dates (2022-03-05) still read correctly.
    d["_date"] = pd.to_datetime(d[date_col], errors="coerce", dayfirst=True)
    bad = int(d["_date"].isna().sum())
    if bad:
        clean_log.append(f"Dropped {bad} rows with unreadable dates in '{date_col}'")
        d = d.dropna(subset=["_date"])
    if d.empty:
        header("Business Performance")
        st.error(f"Could not read any dates in '{date_col}'. Pick another column or choose none.")
        st.stop()
    d["_Year"] = d["_date"].dt.year
    d["_Month"] = d["_date"].dt.month_name().str[:3]
    d["_MonthNo"] = d["_date"].dt.month
    d["_YM"] = d["_date"].dt.year * 100 + d["_date"].dt.month
    d["_Quarter"] = d["_date"].dt.quarter
    d["_Day"] = d["_date"].dt.day_name().str[:3]
    has_date = True

has_age = bool(age)
if has_age:
    d["_AgeGroup"] = pd.cut(pd.to_numeric(d[age], errors="coerce"), AGE_EDGES, labels=AGE_LABELS, right=False).astype(object)
cid = cust_id or cust                    # what counts as "one customer"
group_col = cust_cat or gender            # a customer category, or gender when there is no category

# ---- extreme values (typing mistakes such as an extra zero) can swamp every total, so flag them
outlier_msg = None
_rv = d[rev].dropna()
if len(_rv) >= 20:
    _q1, _q3 = _rv.quantile([0.25, 0.75])
    _fence = _q3 + 10 * (_q3 - _q1)
    if _q3 > _q1:
        _mask = d[rev] > _fence
        if _mask.any():
            with st.sidebar:
                _drop = st.checkbox(f"Exclude {int(_mask.sum())} extreme '{rev}' values", value=False, key="drop_out",
                                    help=f"Values above {fmt(_fence)}; the typical value is about {fmt(_rv.median())}.")
            outlier_msg = (f"{int(_mask.sum())} row{'s' if _mask.sum() != 1 else ''} with a '{rev}' far above the rest (largest: {fmt(_rv.max())}, "
                           f"typical: {fmt(_rv.median())}). They may be typing mistakes and can inflate every total. "
                           "Tick 'Exclude extreme values' in the side panel to remove them.")
            if _drop:
                d = d[~_mask]
                outlier_msg = f"{int(_mask.sum())} extreme '{rev}' values are excluded from all figures."

dims = {}
for label, c in (("Product", prod), ("Category", pcat), ("Customer", cust), ("Location", loc)):
    if c:
        d[c] = d[c].fillna("Unknown").astype(str)
        dims[label] = c

def id_like(c):
    return c == cust_id or bool(re.search(r"(^|[ _\-])id$", c, re.I) or re.search(r"[a-z]ID$", c))


# every numeric column (not IDs / time / age) + the figures the app calculates itself
kpi_columns = [c for c in d.select_dtypes("number").columns
               if not c.startswith("_") and c.lower() not in TIME_NAMES and not id_like(c) and c != age]
derived = ["Transactions"]
if profit_col:
    derived.append("Profit margin")
derived.append("Average sale")
if cid:
    derived.append("Total customers")
if prod:
    derived.append("Total products")
if age and cid:
    derived.append("Average customer age")
derived = [x for x in derived if x not in kpi_columns]
kpi_options = derived + kpi_columns
money_cols = {c for c in (rev, cost, profit_col) if c} | calc_money

with st.sidebar:
    with st.expander("Choose your KPIs", expanded=False):
        kpi_cols = st.multiselect("KPIs to show (columns and calculated figures)", kpi_options,
                                  default=[x for x in ["Transactions", rev, cost, profit_col, "Profit margin", "Total customers",
                                                "Total products", "Average sale"] if x in kpi_options][:5])
        agg = st.radio("Summarise columns as", ["Sum", "Average"], horizontal=True)
        chart_opts = [c for c in kpi_cols if c in kpi_columns] or [rev]
        metric = st.selectbox("Metric for the charts", chart_opts,
                              index=chart_opts.index(profit_col) if profit_col in chart_opts else 0)
        top_n = st.selectbox("Show top", [5, 10, 15, 20], index=1)

    with slicer_box:
        st.markdown("**Slicers**")
        years = st.multiselect("Year", sorted(d["_Year"].unique()), placeholder="All years") if has_date else []
        months = st.multiselect("Month", MONTHS, placeholder="All months") if has_date else []
        dim_sel = {}
        for label, c in dims.items():
            options = sorted(d[c].unique())
            if len(options) > 200:      # e.g. customer IDs: a thousand-item list is unusable
                st.caption(f"{label}: {len(options):,} different values, so no slicer is shown.")
            else:
                dim_sel[c] = st.multiselect(label, options, placeholder="All")

    with st.expander("Data cleaning report", expanded=False):
        for line in clean_log:
            st.write("• " + line)
        st.download_button("Download cleaned data (CSV)", df.to_csv(index=False).encode("utf-8"),
                           file_name="cleaned_data.csv", mime="text/csv")

if not kpi_cols:      # the message goes in the main area, because the KPI box in the side panel may be closed
    header("Business Performance")
    st.warning("Choose at least one KPI column: open 'Choose your KPIs' in the side panel.")
    st.stop()

# ---- page buttons (placed in the sidebar container created earlier)
if "page" not in SS:
    SS["page"] = "overview"


def go_to(p):
    SS["page"] = p


def nav_button(label, key, disabled=False, help_=None, prefix="nav"):
    kw = {"width": "stretch"} if BTN_STRETCH else {"use_container_width": True}
    st.button(label, key=f"{prefix}_{key}", on_click=go_to, args=(key,),
              type="primary" if SS["page"] == key else "secondary", disabled=disabled, help=help_, **kw)


with nav_box:
    st.markdown("**Pages**")
    nav_button("Business overview", "overview")
    nav_button("Product & customer analysis", "product", disabled=not (prod or cust),
               help_=None if (prod or cust) else "Map a Product or Customer column first")
    nav_button("Location analysis", "location", disabled=not loc,
               help_=None if loc else "Map a Location column first")

page = SS["page"]
if page == "product" and not (prod or cust):
    page = "overview"
if page == "location" and not loc:
    page = "overview"

# ---- apply slicers. `base` = everything except the year slicer, so a year can still be compared with the year before.
base = d
if months:
    base = base[base["_Month"].isin(months)]
for c, sel in dim_sel.items():
    if sel:
        base = base[base[c].isin(sel)]
f = base[base["_Year"].isin(years)] if years else base

HEADINGS = {"overview": "Business Performance", "product": "Product & Customer Analysis",
            "location": "Location Analysis"}
NAV_ITEMS = [("Business overview", "overview", True), ("Product & customer", "product", bool(prod or cust)),
             ("Location", "location", bool(loc))]
header(HEADINGS[page], nav=True, pdf=True)
if outlier_msg:
    st.warning(outlier_msg)

if f.empty:
    st.warning("No data for this slicer combination. Clear one or more slicers in the side panel.")
    st.stop()

fn = "sum" if agg == "Sum" else "mean"
cur_for = lambda c: currency if c in money_cols else ""
mcur = cur_for(metric)
SUM = agg == "Sum"


def ranked(col):
    return f.groupby(col)[metric].agg(fn).sort_values(ascending=False)


def entity_table(col):
    """Table of the top performers for one column (product, customer or location)."""
    g = f.groupby(col)
    t = pd.DataFrame({"Orders": g.size(), "Revenue": g[rev].sum()})
    if cost:
        t["Cost"] = g[cost].sum()
    if profit_col:
        t["Profit"] = g[profit_col].sum()
        t["Margin"] = (t["Profit"] / t["Revenue"]).replace([np.inf, -np.inf], np.nan)
    if cid and col != cid:
        t["Customers"] = g[cid].nunique()
    if has_age and cid:
        t["Avg age"] = avg_age(f, col)
    return t.loc[ranked(col).index[:top_n]]


def comparison():
    """What to compare. 2+ years in the data -> year-on-year (latest year vs the year before, same months).
    Only one year -> month-on-month (latest month vs the month before)."""
    if not has_date:
        return None
    y = int(f["_Year"].max())
    cur = f[f["_Year"] == y]
    earlier = [int(v) for v in base["_Year"].unique() if v < y]
    if earlier:
        py = max(earlier)
        last_m = int(cur["_MonthNo"].max())
        prev = base[(base["_Year"] == py) & (base["_MonthNo"] <= last_m)]
        if not prev.empty:
            first_m = int(cur["_MonthNo"].min())
            span_txt = MONTHS[first_m - 1] if first_m == last_m else f"{MONTHS[first_m - 1]}–{MONTHS[last_m - 1]}"
            return cur, prev, "YoY", f"YoY compares {y} with {py} ({span_txt})"
    ym = sorted(f["_YM"].unique())
    if len(ym) < 2:
        return None
    lab = lambda v: f"{MONTHS[v % 100 - 1]} {v // 100}"
    return f[f["_YM"] == ym[-1]], f[f["_YM"] == ym[-2]], "MoM", f"MoM compares {lab(ym[-1])} with {lab(ym[-2])}"


CMP = comparison()


def period_delta(valfn, bad_up=False, pts=False):
    """('▲ +8.4% YoY', 'good') for one KPI. bad_up=True for costs, where a rise is bad news."""
    if CMP is None:
        return None
    cur_df, prev_df, tag, _ = CMP
    try:
        c, p = float(valfn(cur_df)), float(valfn(prev_df))
    except (ZeroDivisionError, TypeError, ValueError):
        return None
    if pts:
        ch, unit = (c - p) * 100, f" pts {tag}"
    elif p:
        ch, unit = (c - p) / abs(p) * 100, f"% {tag}"
    else:
        return None
    if not np.isfinite(ch):
        return None
    if round(ch, 1) == 0:
        return f"▬ 0.0{unit}", "flat"
    up = ch > 0
    return f"{'▲' if up else '▼'} {ch:+.1f}{unit}".replace("-", "−"), ("bad" if up == bad_up else "good")


def delta_note():
    if CMP:
        note(CMP[3] + ". Green = better, red = worse.")


def val_fn(c):
    return lambda x: x[c].agg(fn)


def avg_age(fr, by=None):
    """Average age of CUSTOMERS: each customer counts once, however many orders they placed."""
    keys = list(dict.fromkeys([cid] + ([by] if by else [])))
    one = fr.drop_duplicates(keys)
    return one[age].mean() if by is None else one.groupby(by)[age].mean()


def yoy_ok(c):
    """Only money figures (cost, COGS, sales, revenue, profit) get a year-on-year arrow."""
    return c in money_cols or (any(w in c.lower() for w in YOY_WORDS) and "margin" not in c.lower())


def card_for(name):
    """One KPI card (label, value, sub, delta) for a chosen KPI: a data column or a calculated figure."""
    if name == "Transactions":
        return (name, f"{len(f):,}", "", None)
    if name == "Profit margin":
        return (name, f"{f[profit_col].sum() / f[rev].sum():.1%}" if f[rev].sum() else "n/a", "", None)
    if name == "Average sale":
        return (name, fmt(f[rev].sum() / len(f), currency), "per transaction", None)
    if name == "Total customers":
        return (name, f"{f[cid].nunique():,}", "", None)
    if name == "Total products":
        return (name, f"{f[prod].nunique():,}", "", None)
    if name == "Average customer age":
        return (name, f"{avg_age(f):.1f} yrs", "per customer", None)
    label = name if SUM else f"Average {name}"
    bad_up = any(w in name.lower() for w in ("cost", "cogs")) or name == cost
    delta = period_delta(val_fn(name), bad_up=bad_up) if yoy_ok(name) else None
    return (label, fmt(f[name].agg(fn), cur_for(name)), "", delta)


def show_band(cards):
    kpi_band(cards)
    if any(len(c) > 3 and c[3] for c in cards):
        delta_note()


def kpi_cards_overview():
    return [card_for(c) for c in kpi_cols]


def donut(labels, values, height=300, max_slices=6):
    """Share of a total. Biggest slices + 'Other' so the legend stays readable."""
    ser = pd.Series(list(values), index=[str(x) for x in labels]).clip(lower=0).sort_values(ascending=False)
    if len(ser) > max_slices:
        ser = pd.concat([ser.head(max_slices), pd.Series({"Other": ser.iloc[max_slices:].sum()})])
    fig = go.Figure(go.Pie(labels=[short(x) for x in ser.index], values=ser.values, hole=0.72, sort=False,
                           marker=dict(colors=PIE_COLORS[:len(ser)], line=dict(color=C_STONE, width=1)),
                           textinfo="percent", textposition="outside", textfont=dict(color=TEXT, size=12),
                           hovertemplate="%{label}: %{value:,.0f} (%{percent})<extra></extra>"))
    tidy(fig, height, legend=True)
    fig.update_layout(margin=dict(l=20, r=20, t=24, b=24))
    return fig


# ====================================================================== PAGE 1: BUSINESS OVERVIEW
def page_overview():
    show_band(kpi_cards_overview())
    if KPI_TPL == "banner":
        lead = [(f"Top {lbl.lower()}", short(ranked(c).index[0])) for lbl, c in dims.items() if not ranked(c).empty]
        if has_age and f["_AgeGroup"].notna().any():
            lead.append(("Top age group", str(f.groupby("_AgeGroup")[metric].agg(fn).idxmax())))
        leader_row(lead[:5])
    st.write("")
    needs_date = "Map a Date column in the side panel to see this chart."

    monthly = daily = quarterly = None
    if has_date:
        monthly = f.groupby("_Month")[metric].agg(fn).reindex(MONTHS)
        if SUM:
            monthly = monthly.fillna(0)
        daily = f.groupby("_Day")[metric].agg(fn).reindex(DAYS)
        quarterly = f.groupby("_Quarter")[metric].agg(fn).reindex([1, 2, 3, 4])

    c1, c2 = st.columns([3, 2], gap="medium")
    with c1, st.container(border=True):                                   # G: monthly trend (wide)
        if monthly is None:
            ptitle("Monthly trend", f"{esc(agg)} of {esc(metric)} by month")
            note(needs_date)
        else:
            top3 = monthly.dropna().sort_values(ascending=False).head(3)
            tot = monthly.sum()
            chips = " &nbsp;·&nbsp; ".join(
                f"<b>{esc(m)}</b> {v / tot:.1%}" if SUM and tot else f"<b>{esc(m)}</b> {esc(fmt(v, mcur))}"
                for m, v in top3.items())
            ptitle("Monthly trend", f"Top months{' (share of total)' if SUM else ''}: {chips}")
            mv = list(monthly.values)
            # Put each label where the line is not: peaks above, dips below, climbs up-left, falls up-right
            positions = []
            for i, v in enumerate(mv):
                prev = mv[i - 1] if i > 0 and pd.notna(mv[i - 1]) else v
                nxt = mv[i + 1] if i < len(mv) - 1 and pd.notna(mv[i + 1]) else v
                if pd.isna(v) or (v >= prev and v >= nxt):
                    positions.append("top center")
                elif v <= prev and v <= nxt:
                    positions.append("bottom center")
                else:
                    positions.append("top left" if nxt > v else "top right")
            share = [f"{v / tot:.1%}" if SUM and tot and pd.notna(v) else "" for v in mv]
            fig = go.Figure(go.Scatter(
                x=MONTHS, y=monthly.values, mode="lines+text",
                text=[fmt(v, mcur) if pd.notna(v) else "" for v in monthly.values], textposition=positions,
                textfont=dict(color=TEXT, size=10),
                line=dict(color=CHART_MAIN, width=3.5, shape="spline", smoothing=1.3),   # smooth curve, no markers
                customdata=share,
                hovertemplate="%{x}: %{text}" + (" (%{customdata} of total)" if SUM else "") + "<extra></extra>"))
            vals = [v for v in monthly.values if pd.notna(v)]
            lo, hi = min(vals), max(vals)
            gap = (hi - lo) or abs(hi) or 1
            tidy(fig, 300).update_yaxes(range=[lo - gap * 0.5, hi + gap * 0.3])
            show(fig)
    with c2, st.container(border=True):                                   # H: weekly analysis
        if daily is None:
            ptitle("Weekly analysis")
            note(needs_date)
        else:
            wk = ""
            if SUM and daily.sum():
                share = daily[["Mon", "Tue", "Wed", "Thu", "Fri"]].sum() / daily.sum()
                wk = f"<b>{share:.1%}</b> is made on weekdays"
            ptitle("Weekly analysis", wk or f"{esc(agg)} of {esc(metric)} by weekday")
            colors = [CHART_SECOND if x in ("Sat", "Sun") else CHART_MAIN for x in DAYS]
            show(vbar(DAYS, daily.fillna(0).values, colors, height=300))

    # weekdays vs weekend pie: only when the business trades on both Saturday and Sunday (Sun-Sat)
    wk_sum = f.groupby("_Day")[metric].sum().reindex(DAYS) if has_date else None
    full_week = wk_sum is not None and wk_sum[["Sat", "Sun"]].notna().all() and (wk_sum[["Sat", "Sun"]] != 0).all()
    c3, c4 = st.columns([3, 2], gap="medium") if full_week else (st.container(), None)
    with c3, st.container(border=True):                                   # I: quarterly trend
        ptitle("Quarterly trend", f"{esc(agg)} of {esc(metric)} by quarter")
        if quarterly is None:
            note(needs_date)
        else:
            q = quarterly.fillna(0)
            texts = [fmt(v, mcur) + (f"<br>{v / q.sum():.1%}" if SUM and q.sum() else "") for v in q.values]
            show(vbar([f"Q{i}" for i in q.index], q.values, [CHART_MAIN] * 4, texts, height=300))
    if full_week:
        with c4, st.container(border=True):                               # weekdays vs weekend
            ptitle("Weekdays vs weekend", f"Share of total {esc(metric)}, Sunday to Saturday")
            wd = float(wk_sum[["Mon", "Tue", "Wed", "Thu", "Fri"]].sum())
            we = float(wk_sum[["Sat", "Sun"]].sum())
            fig = go.Figure(go.Pie(labels=["Weekdays (Mon–Fri)", "Weekend (Sat–Sun)"], values=[wd, we], hole=0.72,
                                   marker=dict(colors=[CHART_MAIN, CHART_SECOND], line=dict(color=C_STONE, width=1)),
                                   textinfo="percent", textposition="outside", textfont=dict(color=TEXT, size=13),
                                   sort=False,
                                   hovertemplate="%{label}: %{value:,.0f} (%{percent})<extra></extra>"))
            tidy(fig, 300, legend=True)
            fig.update_layout(margin=dict(l=20, r=20, t=24, b=24))
            if wd + we:
                fig.add_annotation(text=f"<b>{wd / (wd + we):.0%}</b><br>weekdays", showarrow=False,
                                   font=dict(size=16, color=TEXT))
            show(fig)

    # year-on-year monthly lines (needs 2+ years) and a share donut (category, else location)
    years_in = sorted(f["_Year"].unique()) if has_date else []
    share_dim = pcat or loc
    show_years, show_share = len(years_in) >= 2, share_dim is not None
    if show_years or show_share:
        if show_years and show_share:
            c5, c6 = st.columns([3, 2], gap="medium")
        else:
            c5 = c6 = st.container()
        if show_years:
            with c5, st.container(border=True):                           # year vs year by month
                ptitle("Year-on-year by month", f"{esc(agg)} of {esc(metric)}, one line per year")
                fig = go.Figure()
                for i, y in enumerate(years_in):
                    ser = f[f["_Year"] == y].groupby("_Month")[metric].agg(fn).reindex(MONTHS)
                    fig.add_trace(go.Scatter(x=MONTHS, y=ser.values, mode="lines", name=str(y),
                                             line=dict(color=LINE_COLORS[i % 5], width=3, shape="spline", smoothing=1.3),
                                             connectgaps=False,
                                             hovertemplate=f"{y} %{{x}}: %{{y:,.0f}}<extra></extra>"))
                tidy(fig, 300, legend=True)
                show(fig)
        if show_share:
            with c6, st.container(border=True):
                sh_label = "category" if pcat else "location"
                ptitle(f"Share by {sh_label}", f"Share of total {esc(metric)}")
                sh = f.groupby(share_dim)[metric].sum()
                show(donut(sh.index, sh.values))

    with st.container(border=True):                                       # J: top performing indicators
        ptitle("Top performing indicators", f"Leaders by {esc(metric)} ({esc(agg.lower())})")
        series = [(f"Top {k.lower()}", ranked(c)) for k, c in dims.items()]
        if has_date:
            series += [("Best month", monthly.dropna().sort_values(ascending=False)),
                       ("Best weekday", daily.dropna().sort_values(ascending=False)),
                       ("Best quarter", quarterly.dropna().sort_values(ascending=False).rename(lambda i: f"Q{i}"))]
        rows = ""
        for label, s in series:
            if s.empty:
                continue
            share = f"{s.iloc[0] / s.sum():.1%}" if SUM and s.sum() else "–"
            runner = esc(short(s.index[1])) if len(s) > 1 else "–"
            rows += (f"<tr><td>{esc(label)}</td><td>{esc(short(s.index[0]))}</td><td class='num'>{fmt(s.iloc[0], mcur)}</td>"
                     f"<td class='num'>{share}</td><td>{runner}</td></tr>")
        if rows:
            st.markdown("<div class='dtw'><table class='dt'><thead><tr><th>Indicator</th><th>Leader</th>"
                        "<th class='num'>Value</th><th class='num'>Share</th><th>Runner-up</th></tr></thead>"
                        f"<tbody>{rows}</tbody></table></div>", unsafe_allow_html=True)
        else:
            note("Map a Product, Customer, Location or Date column in the side panel.")


# ====================================================================== PAGE 2: PRODUCT & CUSTOMER
def page_product_customer():
    cards = [("Revenue", fmt(f[rev].agg(fn), currency), "", period_delta(val_fn(rev)))]
    if cost:
        cards.append(("Cost", fmt(f[cost].agg(fn), currency), "", period_delta(val_fn(cost), bad_up=True)))
    if profit_col:
        cards.append(("Profit", fmt(f[profit_col].agg(fn), currency), "", period_delta(val_fn(profit_col))))
    if cid:
        cards.append(("Total customers", f"{f[cid].nunique():,}", "", None))
    if prod:
        cards.append(("Total products", f"{f[prod].nunique():,}", "", None))
    if has_age and cid:
        cards.append(("Average customer age", f"{avg_age(f):.1f} yrs", "per customer", None))
    show_band(cards)
    st.write("")

    pm = profit_col or rev                       # "by profit"; revenue when the file has no cost data
    pm_name = "profit" if profit_col else "revenue"

    def ranked_pm(col):
        return f.groupby(col)[pm].sum().sort_values(ascending=False)

    # Top products and top customers sit side by side, so give both the same height
    rows_n = min(top_n, max(f[c].nunique() for c in (prod, cust) if c) if (prod or cust) else 1)
    chart_h = max(250, 34 * rows_n + 30)
    table_h = 34 * (rows_n + 1)

    def chart_panel(label, c):
        with st.container(border=True):
            if not c:
                ptitle(f"Top {label.lower()}s")
                note(f"Map a {label} column in the side panel to see this.")
                return
            ptitle(f"Top {label.lower()}s", f"{esc(agg)} of {esc(metric)}, top {top_n}")
            sr = ranked(c).head(top_n)
            show(hbar(short_unique(sr.index), list(sr.values), chart_h, full=list(sr.index)))

    def table_panel(label, c):
        with st.container(border=True):
            if not c:
                ptitle(f"{label} performance")
                note(f"Map a {label} column in the side panel to see this.")
                return
            ptitle(f"{label} performance", f"Top {top_n} by {esc(metric)}")
            t = entity_table(c)
            t.index = short_unique(t.index)
            st.markdown(table_html(t, label, table_h), unsafe_allow_html=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        chart_panel("Product", prod)
    with c2:
        chart_panel("Customer", cust)

    # ---- customer groups: age group and customer category (or gender)
    groups = []
    if has_age:
        groups.append(("Age group", "_AgeGroup", [a for a in AGE_LABELS if a in set(f["_AgeGroup"].dropna())]))
    if group_col:
        groups.append((group_col, group_col, sorted(f[group_col].dropna().astype(str).unique())))
    for label, gcol, order in groups:
        if not order:
            continue
        fg = f.dropna(subset=[gcol]).copy()
        fg[gcol] = fg[gcol].astype(str)
        n_cust = (fg.groupby(gcol)[cid].nunique() if cid else fg.groupby(gcol).size()).reindex(order).fillna(0)
        by_pm = fg.groupby(gcol)[pm].sum().reindex(order).fillna(0)
        ga, gb = st.columns(2, gap="medium")
        with ga, st.container(border=True):
            ptitle(f"Customers by {label.lower()}", f"Number of different customers, {len(order)} groups")
            if len(order) <= 6 and label != "Age group":
                show(donut(n_cust.index, n_cust.values))
            else:
                tot = n_cust.sum()
                show(vbar(order, n_cust.values, [CHART_MAIN] * len(order),
                          [f"{int(v):,}" + (f"<br>{v / tot:.0%}" if tot else "") for v in n_cust.values], height=300))
        with gb, st.container(border=True):
            ptitle(f"{pm_name.capitalize()} by {label.lower()}", f"Total {pm_name}" + ("" if profit_col else " (no cost data in this file)"))
            tot = by_pm.sum()
            show(vbar(order, by_pm.values, [CHART_SECOND] * len(order),
                      [fmt(v, currency) + (f"<br>{v / tot:.0%}" if tot else "") for v in by_pm.values], height=300))

    # ---- top 5 products for each customer group
    if prod:
        for label, gcol, order in groups:
            if not order:
                continue
            with st.container(border=True):
                ptitle(f"Top 5 products by {label.lower()}", f"Best sellers of each group, by {pm_name}")
                head = "".join(f"<th>{esc(g)}</th>" for g in order)
                tops = []
                for g in order:
                    sub = f[f[gcol].astype(str) == g] if gcol != "_AgeGroup" else f[f[gcol] == g]
                    tops.append(sub.groupby(prod)[pm].sum().sort_values(ascending=False).head(5))
                rows = ""
                for i in range(5):
                    cells = ""
                    for sr in tops:
                        cells += (f"<td>{i + 1}. {esc(short(sr.index[i]))}<br><span style='color:{C_MUTED}'>"
                                  f"{esc(fmt(sr.iloc[i], currency))}</span></td>" if i < len(sr) else "<td>–</td>")
                    rows += f"<tr>{cells}</tr>"
                st.markdown(f"<div class='dtw'><table class='dt'><thead><tr>{head}</tr></thead><tbody>{rows}</tbody>"
                            "</table></div>", unsafe_allow_html=True)

    c3, c4 = st.columns(2, gap="medium")
    with c3:
        table_panel("Product", prod)
    with c4:
        table_panel("Customer", cust)


# ====================================================================== PAGE 3: LOCATION
def page_location():
    s = ranked(loc)
    g = f.groupby(loc)
    cards = [("Locations", f"{len(s):,}", ""),
             ("Top location", str(s.index[0]),
              fmt(s.iloc[0], mcur) + (f" · {s.iloc[0] / s.sum():.1%}" if SUM and s.sum() else ""))]
    if len(s) > 1:
        cards.append(("Lowest location", str(s.index[-1]), fmt(s.iloc[-1], mcur)))
        cards.append(("Gap, top vs lowest", fmt(s.iloc[0] - s.iloc[-1], mcur), ""))
    if profit_col:
        m = (g[profit_col].sum() / g[rev].sum()).replace([np.inf, -np.inf], np.nan).dropna()
        if not m.empty:
            cards.append(("Best margin", str(m.idxmax()), f"{m.max():.1%}"))
    kpi_band(cards)
    st.write("")

    c1, c2 = st.columns(2, gap="medium")
    with c1, st.container(border=True):                                   # G: performance by location
        ptitle("Performance by location", f"{esc(agg)} of {esc(metric)}, top {top_n}")
        top = s.head(top_n)
        show(hbar(list(top.index), list(top.values), 290))
    with c2, st.container(border=True):                                   # H: monthly trend by location
        ptitle("Monthly trend by location", "Top 5 locations")
        if not has_date:
            note("Map a Date column in the side panel to see this chart.")
        else:
            fig = go.Figure()
            for i, name in enumerate(s.index[:5]):
                ser = (f[f[loc] == name].groupby("_Month")[metric].agg(fn).reindex(MONTHS))
                if SUM:
                    ser = ser.fillna(0)
                fig.add_trace(go.Scatter(x=MONTHS, y=ser.values, mode="lines", name=str(name),
                                         line=dict(color=LINE_COLORS[i % 5], width=3, shape="spline", smoothing=1.3,
                                                   dash=["solid", "dash", "dot", "dashdot", "longdash"][i % 5]),
                                         hovertemplate=f"{esc(name)} %{{x}}: %{{y:,.0f}}<extra></extra>"))
            tidy(fig, 290, legend=True)
            show(fig)

    c3, c4 = st.columns([3, 2], gap="medium")
    with c3, st.container(border=True):                                   # I: margin / average sale
        if profit_col:
            ptitle("Profit margin by location", "Profit as a share of revenue")
            mm = (g[profit_col].sum() / g[rev].sum()).replace([np.inf, -np.inf], np.nan).dropna()
            mm = mm.sort_values(ascending=False).head(top_n)
            fig = go.Figure(go.Bar(x=[str(x) for x in mm.index], y=mm.values, marker_color=CHART_MAIN,
                                   text=[f"{v:.1%}" for v in mm.values], textposition="outside", cliponaxis=False,
                                   textfont=dict(color=TEXT, size=11), hovertemplate="%{x}: %{text}<extra></extra>"))
            tidy(fig, 290).update_yaxes(range=span(list(mm.values)))
        else:
            ptitle("Average sale by location", f"Average {esc(rev)} per transaction")
            av = g[rev].mean().sort_values(ascending=False).head(top_n)
            fig = go.Figure(go.Bar(x=[str(x) for x in av.index], y=av.values, marker_color=CHART_MAIN,
                                   text=[fmt(v, currency) for v in av.values], textposition="outside",
                                   cliponaxis=False, textfont=dict(color=TEXT, size=11),
                                   hovertemplate="%{x}: %{text}<extra></extra>"))
            tidy(fig, 290).update_yaxes(range=span(list(av.values)))
        show(fig)
    with c4, st.container(border=True):                                   # share of the total
        ptitle("Share by location", f"Share of total {esc(metric)}")
        sh = f.groupby(loc)[metric].sum()
        show(donut(sh.index, sh.values))

    with st.container(border=True):                                       # J: location table
        ptitle("Location performance", f"Top {top_n} by {esc(metric)}")
        st.markdown(table_html(entity_table(loc), "Location"), unsafe_allow_html=True)


{"overview": page_overview, "product": page_product_customer, "location": page_location}[page]()

with st.expander("Preview of the cleaned data (first 100 rows)"):
    st.dataframe(df.head(100))
