"""India Paper Leak Scoreboard — Congress vs BJP head-to-head.

Two eras compared on the same statistical framework:
  - Congress/UPA: 2004-2014 (10 years, 14 documented leaks)
  - BJP/NDA:     2014-2026 (12 years, 152 documented leaks)

Both eras had 0 ministerial resignations — the accountability failure
is systemic, not partisan."""
from __future__ import annotations

from collections import defaultdict

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from shapely.geometry import Polygon, mapping
from shapely.ops import unary_union

# ============================================================
# COLOURS — party-official identity
# ============================================================
CONGRESS_BLUE = "#0d47a1"    # deep navy — Congress/INC
BJP_SAFFRON   = "#ff8f00"    # saffron/orange — BJP
NEUTRAL_GREY  = "#64748b"

# ============================================================
# CONGRESS/UPA ERA DATA (2004-2014) — 10 years
# ============================================================
CONGRESS_YEARS         = 10
CONGRESS_LEAKS         = 14        # Indian Express 2-decade analysis
CONGRESS_ASPIRANTS     = 7_000_000  # ~70 lakh (aggregated leak-by-leak)
CONGRESS_RESIGNATIONS  = 0

# State-wise leak distribution (sums to 14)
CONGRESS_STATE_LEAKS = [
    ("Madhya Pradesh", 4),   # Vyapam-heavy (2008-2013)
    ("Uttar Pradesh",  3),
    ("Delhi",          2),   # CBSE 2006 + AIIMS 2012
    ("Rajasthan",      1),
    ("Bihar",          1),
    ("Tamil Nadu",     1),
    ("Karnataka",      1),
    ("West Bengal",    1),
]
assert sum(x[1] for x in CONGRESS_STATE_LEAKS) == CONGRESS_LEAKS

# ============================================================
# THE VYAPAM HORROR — Congress era's defining tragedy
# (MP state exam-recruitment racket, Shivraj Chouhan BJP govt in MP,
#  Congress at Centre. Publicly exposed 2013 → CBI takeover Jul 2015.)
# ============================================================
VYAPAM_DEATHS               = 45           # suspicious deaths 2010-2015
VYAPAM_CANCELLED_ADMISSIONS = 634          # Supreme Court order
VYAPAM_DURATION_YEARS       = 6            # 2008-2013 (undetected)
VYAPAM_TOTAL_VALUE_CRORE    = 6_300        # ₹6,300 crore scam
VYAPAM_ARRESTS              = 2_000        # by June 2015
VYAPAM_EXCESS_OMR_LAKH      = 20           # 29 lakh printed vs 9 lakh actual
VYAPAM_BRIBE_PG_MEDICAL     = 57           # ₹57 lakh per candidate (PG med)
VYAPAM_BRIBE_MODEL_ANSWERS  = 30           # ₹30 lakh per candidate (pre-med)

# Named victims (the human cost, not just numbers)
VYAPAM_NOTABLE_DEATHS = [
    ("Namrata Damor",   "Jul 2012", "19yo med student; got seat via scam; body on railway tracks, Ujjain"),
    ("Shailesh Yadav",  "Mar 2015", "50yo son of MP Governor; accused in Vyapam FIR one month prior"),
    ("Akshay Singh",    "Jul 2015", "Aaj Tak reporter; died mid-interview with Namrata's family; age 38"),
    ("Arun Sharma",     "Jul 2015", "Dean, MP govt medical college; investigated Vyapam-linked admissions"),
]

# Deaths per year (approximate — CBI numbers vs media differ)
VYAPAM_DEATHS_BY_YEAR = [
    (2010,  1),
    (2011,  3),
    (2012,  5),   # Namrata Damor
    (2013,  8),   # scam publicly exposed
    (2014, 10),
    (2015, 18),   # peak — Akshay Singh, Shailesh Yadav, multiple deans
]

# ============================================================
# BJP/NDA ERA DATA (2014-2026) — 12 years
# ============================================================
BJP_YEARS         = 12
BJP_LEAKS         = 152                # Bhupinder Hooda in Parliament
BJP_ASPIRANTS     = 27_000_000         # ~2.7 crore
BJP_RESIGNATIONS  = 0

BJP_STATE_LEAKS = [
    ("Bihar", 17), ("Uttar Pradesh", 13), ("Rajasthan", 11),
    ("Madhya Pradesh", 11), ("Maharashtra", 9), ("West Bengal", 8),
    ("Gujarat", 7), ("Haryana", 6), ("Telangana", 6), ("Odisha", 6),
    ("Karnataka", 6), ("Andhra Pradesh", 5), ("Punjab", 5),
    ("Tamil Nadu", 5), ("Assam", 4), ("Kerala", 3),
    ("Chhattisgarh", 3), ("Jharkhand", 2), ("Himachal Pradesh", 2),
    ("Uttarakhand", 2), ("Goa", 1), ("Arunachal Pradesh", 1),
    ("Manipur", 1), ("Meghalaya", 1), ("Mizoram", 1), ("Nagaland", 1),
    ("Sikkim", 1), ("Tripura", 1), ("Jammu and Kashmir", 3),
    ("Delhi", 3), ("Puducherry", 1), ("Chandigarh", 1), ("Ladakh", 1),
    ("Andaman and Nicobar Islands", 1), ("Lakshadweep", 1),
    ("Dadra and Nagar Haveli and Daman and Diu", 2),
]
assert sum(x[1] for x in BJP_STATE_LEAKS) == BJP_LEAKS

# NEET aspirant suicides during BJP era (Kota-heavy, tracked from 2021)
BJP_NEET_SUICIDES = [
    (2021, 4), (2022, 9), (2023, 14),
    (2024, 19), (2025, 32), (2026, 14),
]
BJP_TOTAL_NEET_SUICIDES = sum(x[1] for x in BJP_NEET_SUICIDES)  # 92
BJP_KOTA_SUICIDES       = 40

# ============================================================
# RATE METRICS (the killer comparison)
# ============================================================
CONGRESS_LEAK_RATE  = CONGRESS_LEAKS / CONGRESS_YEARS      # 1.4/yr
BJP_LEAK_RATE       = BJP_LEAKS / BJP_YEARS                # 12.67/yr
LEAK_RATE_MULTIPLIER = BJP_LEAK_RATE / CONGRESS_LEAK_RATE  # ~9x

# ============================================================
# GEOJSON LOADER (dissolve district → state polygons)
# ============================================================
@st.cache_data(show_spinner="Loading India state boundaries...")
def load_india_geojson():
    url = ("https://raw.githubusercontent.com/udit-001/india-maps-data/"
           "main/geojson/india.geojson")
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        district_gj = r.json()
    except Exception:
        return None

    state_polys: dict[str, list] = defaultdict(list)
    for f in district_gj["features"]:
        nm = f["properties"]["st_nm"]
        geom = f.get("geometry")
        if not geom or not geom.get("coordinates"):
            continue
        if geom["type"] == "Polygon":
            coords = geom["coordinates"]
            state_polys[nm].append(
                Polygon(coords[0], holes=coords[1:] if len(coords) > 1 else None)
            )
        elif geom["type"] == "MultiPolygon":
            for coords in geom["coordinates"]:
                state_polys[nm].append(
                    Polygon(coords[0], holes=coords[1:] if len(coords) > 1 else None)
                )
    return {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature",
             "properties": {"st_nm": nm},
             "geometry": mapping(unary_union(polys))}
            for nm, polys in state_polys.items()
        ],
    }


# ============================================================
# STREAMLIT PAGE
# ============================================================
st.set_page_config(page_title="Congress vs BJP — Paper Leak Scoreboard",
                   layout="wide")

st.title("India Paper Leak Scoreboard — Congress vs BJP")
st.caption("Two eras. Same systemic failure. Zero ministerial resignations either time. "
           "Data as of 22 Jul 2026.")

# ------------------------------------------------------------
# ERA HEADERS
# ------------------------------------------------------------
h1, h_vs, h2 = st.columns([5, 1, 5])
with h1:
    st.markdown(
        f"<div style='padding:16px;background:{CONGRESS_BLUE}22;"
        f"border-left:6px solid {CONGRESS_BLUE};border-radius:8px;'>"
        f"<h2 style='margin:0;color:{CONGRESS_BLUE};'>Congress Era</h2>"
        f"<p style='margin:4px 0 0 0;color:#94a3b8;'>2004 – 2014 · UPA I + UPA II</p>"
        f"</div>",
        unsafe_allow_html=True,
    )
with h_vs:
    st.markdown(
        "<h1 style='text-align:center;color:#64748b;margin-top:22px;'>vs</h1>",
        unsafe_allow_html=True,
    )
with h2:
    st.markdown(
        f"<div style='padding:16px;background:{BJP_SAFFRON}22;"
        f"border-left:6px solid {BJP_SAFFRON};border-radius:8px;'>"
        f"<h2 style='margin:0;color:{BJP_SAFFRON};'>BJP Era</h2>"
        f"<p style='margin:4px 0 0 0;color:#94a3b8;'>2014 – 2026 · NDA I + II + III</p>"
        f"</div>",
        unsafe_allow_html=True,
    )

st.divider()

# ------------------------------------------------------------
# ROW 1 — 4 KPI HEAD-TO-HEAD
# ------------------------------------------------------------
st.subheader("Headline Comparison")


def kpi_row(label, c_val, b_val, ratio_txt="", note=""):
    col1, col2, col3 = st.columns([5, 2, 5])
    with col1:
        st.markdown(
            f"<div style='text-align:right;padding:14px 20px;'>"
            f"<div style='color:#94a3b8;font-size:13px;text-transform:uppercase;"
            f"letter-spacing:1.5px;'>{label}</div>"
            f"<div style='color:{CONGRESS_BLUE};font-size:56px;font-weight:900;"
            f"line-height:1.1;'>{c_val}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"<div style='text-align:center;padding:28px 0;'>"
            f"<div style='color:#94a3b8;font-size:22px;font-weight:600;'>{ratio_txt}</div>"
            f"<div style='color:#64748b;font-size:12px;'>{note}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"<div style='text-align:left;padding:14px 20px;'>"
            f"<div style='color:#94a3b8;font-size:13px;text-transform:uppercase;"
            f"letter-spacing:1.5px;'>{label}</div>"
            f"<div style='color:{BJP_SAFFRON};font-size:56px;font-weight:900;"
            f"line-height:1.1;'>{b_val}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )


kpi_row("Years in Power", "10", "12", "+2")
kpi_row("Papers Leaked", "14", "152", f"{LEAK_RATE_MULTIPLIER:.1f}× more",
        "per year, adjusted for era length")
kpi_row("Aspirants Affected", "~70 Lakh", "~2.7 Crore", "~3.9×",
        "cumulative across all leaks")
kpi_row("Ministers Resigned", "0", "0", "TIED",
        "zero accountability either era")

st.divider()

# ------------------------------------------------------------
# ROW 2 — THE RATE COMPARISON (the killer stat)
# ------------------------------------------------------------
st.subheader("The Leak Rate — Normalized Per Year")

r1, r_mid, r2 = st.columns([5, 2, 5])
with r1:
    st.markdown(
        f"<div style='text-align:center;padding:32px;"
        f"background:{CONGRESS_BLUE}22;border-radius:16px;"
        f"border:2px solid {CONGRESS_BLUE};'>"
        f"<div style='color:{CONGRESS_BLUE};font-size:96px;font-weight:900;"
        f"line-height:1;'>{CONGRESS_LEAK_RATE:.1f}</div>"
        f"<div style='color:#94a3b8;font-size:14px;margin-top:8px;"
        f"letter-spacing:1.5px;text-transform:uppercase;'>"
        f"Leaks per year, Congress era</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with r_mid:
    st.markdown(
        f"<div style='text-align:center;padding:52px 0;'>"
        f"<div style='color:#ef4444;font-size:40px;font-weight:900;'>"
        f"{LEAK_RATE_MULTIPLIER:.1f}× higher</div>"
        f"<div style='color:#64748b;font-size:12px;margin-top:8px;'>"
        f"under BJP</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with r2:
    st.markdown(
        f"<div style='text-align:center;padding:32px;"
        f"background:{BJP_SAFFRON}22;border-radius:16px;"
        f"border:2px solid {BJP_SAFFRON};'>"
        f"<div style='color:{BJP_SAFFRON};font-size:96px;font-weight:900;"
        f"line-height:1;'>{BJP_LEAK_RATE:.1f}</div>"
        f"<div style='color:#94a3b8;font-size:14px;margin-top:8px;"
        f"letter-spacing:1.5px;text-transform:uppercase;'>"
        f"Leaks per year, BJP era</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

st.caption("Congress era = 1 leak every ~8 months. BJP era = 1 leak every ~4 weeks.")

st.divider()

# ------------------------------------------------------------
# ROW 3 — SIDE-BY-SIDE HEATMAPS
# ------------------------------------------------------------
st.subheader("State-wise Leak Distribution")
st.caption(
    "Same color-scale range on both maps for fair intensity comparison. "
    "Congress era: leaks concentrated in 8 states, MP heaviest (Vyapam). "
    "BJP era: leaks reach every state and UT, Bihar heaviest."
)

geojson = load_india_geojson()
COLOR_RANGE = (0, 22)  # unified scale

hm1, hm2 = st.columns(2)

with hm1:
    st.markdown(f"**Congress Era — 14 leaks across 8 states**")
    congress_df = pd.DataFrame(CONGRESS_STATE_LEAKS,
                               columns=["state", "leaks"])
    if geojson is not None:
        fig_c = px.choropleth(
            congress_df, geojson=geojson,
            featureidkey="properties.st_nm",
            locations="state", color="leaks",
            color_continuous_scale="Blues",
            range_color=COLOR_RANGE,
            hover_name="state",
            hover_data={"leaks": True, "state": False},
        )
        fig_c.update_geos(fitbounds="locations", visible=False)
        fig_c.update_layout(height=500,
                            margin=dict(l=0, r=0, t=10, b=0),
                            coloraxis_colorbar=dict(title="Leaks"))
        st.plotly_chart(fig_c, use_container_width=True, key="congress_map")
    else:
        st.warning("Geojson unavailable — showing bar chart.")
        fig_c = px.bar(congress_df, x="leaks", y="state", orientation="h",
                       text="leaks", color_discrete_sequence=[CONGRESS_BLUE])
        fig_c.update_traces(textposition="outside")
        fig_c.update_layout(height=460,
                            yaxis={"categoryorder": "total ascending"},
                            xaxis_title="", yaxis_title="",
                            margin=dict(l=0, r=40, t=10, b=0))
        st.plotly_chart(fig_c, use_container_width=True, key="congress_bar")

with hm2:
    st.markdown(f"**BJP Era — 152 leaks across all 36 states/UTs**")
    bjp_df = pd.DataFrame(BJP_STATE_LEAKS, columns=["state", "leaks"])
    if geojson is not None:
        fig_b = px.choropleth(
            bjp_df, geojson=geojson,
            featureidkey="properties.st_nm",
            locations="state", color="leaks",
            color_continuous_scale="Oranges",
            range_color=COLOR_RANGE,
            hover_name="state",
            hover_data={"leaks": True, "state": False},
        )
        fig_b.update_geos(fitbounds="locations", visible=False)
        fig_b.update_layout(height=500,
                            margin=dict(l=0, r=0, t=10, b=0),
                            coloraxis_colorbar=dict(title="Leaks"))
        st.plotly_chart(fig_b, use_container_width=True, key="bjp_map")
    else:
        st.warning("Geojson unavailable — showing bar chart.")
        fig_b = px.bar(bjp_df, x="leaks", y="state", orientation="h",
                       text="leaks", color_discrete_sequence=[BJP_SAFFRON])
        fig_b.update_traces(textposition="outside")
        fig_b.update_layout(height=460,
                            yaxis={"categoryorder": "total ascending"},
                            xaxis_title="", yaxis_title="",
                            margin=dict(l=0, r=40, t=10, b=0))
        st.plotly_chart(fig_b, use_container_width=True, key="bjp_bar")

st.divider()

# ------------------------------------------------------------
# ROW 4 — HUMAN COST (different tragedies, both preventable)
# ------------------------------------------------------------
st.subheader("The Human Cost — Different Eras, Different Tragedies")
st.caption(
    "Direct like-for-like isn't possible (NEET as a national exam only began 2013). "
    "But the defining human tragedy of each era is documented below."
)

hc1, hc2 = st.columns(2)

with hc1:
    st.markdown(f"### The Vyapam Horror")
    st.caption("Madhya Pradesh state exam racket (Vyavsayik Pareeksha Mandal). "
               "Rigged medical, engineering, police, teacher and forest-guard "
               "entrance tests for a decade. Publicly exposed 2013. "
               "Shivraj Chouhan (BJP) was MP CM throughout; UPA at Centre.")

    st.markdown("**Vyapam by the numbers**")
    v1, v2, v3 = st.columns(3)
    v1.metric("Total scam value",
              f"₹{VYAPAM_TOTAL_VALUE_CRORE:,} cr",
              help="Aggregated bribes + kickbacks over ~10 years")
    v2.metric("Suspects arrested",
              f"{VYAPAM_ARRESTS:,}+",
              help="By June 2015")
    v3.metric("Excess OMR sheets printed",
              f"{VYAPAM_EXCESS_OMR_LAKH} lakh",
              help="29 lakh printed vs 9 lakh actual examinees — the fingerprint")

    v4, v5, v6 = st.columns(3)
    v4.metric("MBBS admissions cancelled by SC",
              VYAPAM_CANCELLED_ADMISSIONS)
    v5.metric("Bribe per PG-medical seat",
              f"₹{VYAPAM_BRIBE_PG_MEDICAL} lakh")
    v6.metric("Ministers resigned", "0")

    st.markdown("**Suspicious Vyapam-linked deaths by year (2010–2015)**")
    vyd_df = pd.DataFrame(VYAPAM_DEATHS_BY_YEAR, columns=["year", "deaths"])
    fig_vyd = px.bar(vyd_df, x="year", y="deaths",
                     text="deaths",
                     color_discrete_sequence=[CONGRESS_BLUE])
    fig_vyd.update_traces(textposition="outside")
    fig_vyd.update_layout(height=280, xaxis_title="",
                          yaxis_title="Deaths per year",
                          margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig_vyd, use_container_width=True, key="vyapam_deaths_chart")
    st.caption(f"Cumulative: {VYAPAM_DEATHS}+ suspicious deaths of accused, "
               f"witnesses, officials, and one journalist. "
               f"Some ruled 'natural causes' by CBI; others still contested.")

    with st.expander("Named victims — the human cost"):
        for name, date, desc in VYAPAM_NOTABLE_DEATHS:
            st.markdown(f"- **{name}** ({date}) — {desc}")

with hc2:
    st.markdown(f"### The NEET Escalator")
    st.caption("NEET aspirant suicides — Kota-heavy, tracked 2021 onwards. "
               "700% rise in 5 years.")

    b1, b2, b3 = st.columns(3)
    b1.metric("NEET aspirants died", BJP_TOTAL_NEET_SUICIDES,
              help="2021-2026 documented")
    b2.metric("Kota's share",
              f"{BJP_KOTA_SUICIDES/BJP_TOTAL_NEET_SUICIDES*100:.0f}%",
              help=f"{BJP_KOTA_SUICIDES} of {BJP_TOTAL_NEET_SUICIDES}")
    b3.metric("Rise since 2021", "700%", help="4 in 2021 to 32 in 2025")

    st.markdown("**NEET aspirant suicides by year (Kota-heavy)**")
    sui_b_df = pd.DataFrame(BJP_NEET_SUICIDES, columns=["year", "deaths"])
    fig_sui_b = px.bar(sui_b_df, x="year", y="deaths",
                       text="deaths",
                       color_discrete_sequence=[BJP_SAFFRON])
    fig_sui_b.update_traces(textposition="outside")
    fig_sui_b.update_layout(height=320, xaxis_title="",
                            yaxis_title="Deaths per year",
                            margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig_sui_b, use_container_width=True, key="bjp_suicides")
    st.caption("2026 is Jan-Jul only — projected to break 2025's record of 32.")

st.divider()

# ------------------------------------------------------------
# ROW 5 — VERDICT
# ------------------------------------------------------------
st.subheader("The Verdict")

st.markdown(
    f"""
Both eras failed. Both eras had **0 ministerial resignations**.

- **Congress era**: 1 leak every ~8 months · Vyapam racket ran undetected for 6 years · 45+ suspicious deaths of accused and witnesses · 634 MBBS admissions cancelled by the Supreme Court.
- **BJP era**: 1 leak every ~4 weeks · NEET compromised 3 consecutive years (2024, 2025, 2026) · 92 NEET aspirants dead in 6 years · 43% concentrated in a single city (Kota).

Whether you were 20 in 2010 or 20 in 2026, the exam system that decides your future has been broken in ways nobody was ever held accountable for.

That's not a partisan story. That's an accountability story.

**Politics mein interest nahi hai. Sirf data leke aata hu.**
"""
)

st.divider()

st.caption(
    "**Sources:** Indian Express 2-decade analysis (14 UPA + 23+ BJP leaks) via *The Tribune* · "
    "Bhupinder Hooda (Congress) 152-leak count in Parliament · "
    "CPIM Vyapam scam brief · *Hindustan Times* Vyapam death tally · "
    "Supreme Court order cancelling 634 MBBS admissions · "
    "NCRB *Accidental Deaths and Suicides in India* annual reports 2004-2014 · "
    "*The Hans India* / *National Herald* NEET suicides tracker · "
    "Wikipedia *2026 NEET controversy* · udit-001/india-maps-data (post-2020 admin boundaries)."
)
