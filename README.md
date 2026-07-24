# India Paper Leak Scoreboard — Congress vs BJP

A Streamlit dashboard comparing India's exam-integrity failure across two eras:

- **Congress era (UPA I + II, 2004–2014):** 10 years, 14 documented paper leaks, ~70 lakh aspirants affected
- **BJP era (NDA I + II + III, 2014–2026):** 12 years, 152 documented paper leaks, ~2.7 crore aspirants affected
- **Ministers who resigned in either era: 0**

Both parties failed. The accountability failure is systemic, not partisan.

**Data as of 22 July 2026.**

---

## What the dashboard shows

**Era headers** — colour-coded side-by-side banners (Congress navy vs BJP saffron)

**4 KPI head-to-head** — years, papers leaked, aspirants affected, ministers resigned. Every metric shown with a ratio in the middle column.

**Leak rate comparison** — the killer stat:
- Congress: **1.4 leaks/year** (1 every ~8 months)
- BJP: **12.7 leaks/year** (1 every ~4 weeks)
- **BJP era rate is 9× higher**

**Side-by-side heatmaps** — India choropleth for both eras with a unified colour range for fair intensity comparison. Congress era: 14 leaks in 8 states. BJP era: 152 leaks across all 36 states/UTs.

**Human cost split (era-appropriate):**

- **The Vyapam Horror (Congress era):**
  Madhya Pradesh state exam racket (2004–2013). Ran undetected for 6 years.
  - Total scam value: **₹6,300 crore**
  - Suspects arrested: **2,000+**
  - Excess OMR sheets printed: **20 lakh** (29L printed vs 9L actual — the fingerprint)
  - MBBS admissions cancelled by SC: **634**
  - Bribe per PG medical seat: **₹57 lakh**
  - **45+ suspicious deaths (2010–2015)** of accused, witnesses, medical college deans, and one journalist (Akshay Singh of Aaj Tak, died mid-interview while investigating a Vyapam-linked medical student's death)
  - Vyapam-linked deaths shown as a year-by-year bar chart
  - Named-victims block (Namrata Damor, Shailesh Yadav, Akshay Singh, Arun Sharma)

- **The NEET Escalator (BJP era):**
  NEET aspirant suicides tracked from 2021 (Kota-heavy).
  - 92 NEET aspirants died 2021–2026
  - 43% concentrated in one city (Kota)
  - 700% rise from 2021 to 2025

**Verdict block** — both eras had zero ministerial accountability. Frame is systemic, not partisan.

---

## Tech

- **Streamlit** for the UI
- **Plotly** for the two side-by-side choropleths and comparison bar charts
- **Shapely** for dissolving 760 district-level polygons into 36 clean state MultiPolygons (removes internal district borders so only state boundaries render)
- **India admin boundaries** from [udit-001/india-maps-data](https://github.com/udit-001/india-maps-data) — post-2020, 36 states/UTs, full northern claim including Aksai Chin

Party-official colours throughout — Congress navy (`#0d47a1`) and BJP saffron (`#ff8f00`) — for instant visual identification.

---

## Run locally

```bash
git clone https://github.com/Aditya-Sakpal/congress_paper_leak.git
cd congress_paper_leak
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

---

## Data sources

- **Leak counts (14 UPA vs 23+ BJP baseline):** Indian Express 2-decade analysis via [The Tribune](https://www.tribuneindia.com/news/india/not-just-2026-neet-over-90-exam-leaks-irregularities-reported-in-two-decades/)
- **152-leak count (BJP era):** Congress MP Bhupinder Hooda in Parliament, via [The Tribune](https://www.tribuneindia.com/news/haryana/hooda-alleges-over-152-paper-leaks-under-bjp-rule-seeks-dharmendra-pradhans-resignation/)
- **Vyapam scam brief:** [CPIM](https://cpim.org/vyapam-scam/), [Hindustan Times](https://www.pressreader.com/india/hindustan-times-amritsar/20150629/282157879900960)
- **Akshay Singh case:** [Committee to Protect Journalists](https://cpj.org/data/people/akshay-singh/), [TIME](https://time.com/3946288/india-test-rigging-scam-akshay-singh-vyapam/)
- **NEET suicides:** *The Hans India*, *National Herald*, *Careers360*
- **State/UT boundaries:** udit-001/india-maps-data

All figures cited inline in the dashboard footer.

---

## Why this exists

The 2026 NEET protests reignited the paper-leak debate, but most coverage stayed within one political era. This dashboard puts both on the same page, normalised per year, with the human cost of each era documented in its own terms.

Congress era: 45+ died in Vyapam. Zero ministers resigned.
BJP era: 92 NEET aspirants died. Zero ministers resigned.

Politics mein interest nahi hai. Sirf data leke aata hu.

Follow [@ai_with_adi_01](https://www.instagram.com/ai_with_adi_01/) for more Indian political data breakdowns.
