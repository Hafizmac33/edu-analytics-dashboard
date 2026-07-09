# EduAtlas — Bangladesh Education Analytics Dashboard

A modern, responsive, interactive analytics dashboard built with **Dash (Plotly)**
on the national education-institute registry of Bangladesh (36,000+ institutes,
64 districts, EIIN-coded). The UI takes its cues from Power BI / Tableau:
a fixed filter sidebar, KPI cards, cross-filtering visuals, drill-downs and a
record-level explorer — with full light/dark theming.

---

## Features

| Area | What you get |
|---|---|
| Layout | Fixed navbar + collapsible sidebar, responsive down to mobile |
| KPIs | Six live KPI cards that react to every filter |
| Charts | Plotly Express + Graph Objects: bars, donuts, choropleth map, treemap, sunburst, heatmap |
| Filters | Eight global multi-select filters (persist across pages) |
| Cross-filtering | Click any bar / slice / district to filter the whole page; active selections show as removable chips |
| Drill-down | Type → level breakdown (Overview), district → upazila (Geography), native drill in treemap & sunburst (Analytics) |
| Geo | District choropleth from a bundled, pre-simplified GeoJSON — no tile server or API token needed |
| Search | Navbar search (name, EIIN, address, upazila…) — press Enter to jump to the table |
| Table | Server-side pagination + sorting over the full dataset |
| Export | Filtered CSV download (navbar = global, table page = same view); every chart downloads as hi-res PNG via its toolbar |
| Theming | Light/dark mode, persisted in localStorage, applied to charts and UI alike |
| Motion | Smooth card entrances, chart transitions, hover lifts — `prefers-reduced-motion` respected |

## Project structure

```
edu-analytics-dashboard/
├── app.py                     # App shell: stores, theme, chips, search, export
├── requirements.txt
├── README.md
├── assets/                    # Auto-loaded by Dash
│   ├── styles.css             # Design tokens (light/dark), layout, animations
│   └── app.js                 # Mobile sidebar behaviour
├── components/
│   ├── icons.py               # Inline SVG icon set
│   ├── navbar.py              # Brand, search, export, theme toggle
│   ├── sidebar.py             # Navigation + global filter panel
│   └── kpi_cards.py           # KPI card factory
├── pages/                     # Dash Pages (auto-registered routes)
│   ├── overview.py            # /             KPIs + cross-filter charts + drill
│   ├── geography.py           # /geography    Choropleth + upazila drill-down
│   ├── analytics.py           # /analytics    Treemap, sunburst, heatmap
│   └── institutions.py        # /institutions Search + paginated table + export
├── data/
│   ├── edu_institutes.xlsx            # Source registry (sheet "All")
│   ├── bd_districts.geojson           # 64 districts, simplified (~250 KB)
│   ├── bd_district_centroids.json     # District representative points
│   └── processed/                     # Auto-created CSV cache (fast restarts)
└── utils/
    ├── data_loader.py         # Load + clean + cache the registry
    ├── filters.py             # Sidebar / cross-filter / search engine
    ├── geo.py                 # GeoJSON, centroids, district → division
    └── theme.py               # Palette + Plotly light/dark templates
```

## Quick start

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
python app.py
```

Open **http://127.0.0.1:8050**. The first launch parses the Excel file and
writes `data/processed/institutes_clean.csv`; later launches start in ~1 s.

### Production

```bash
pip install gunicorn
gunicorn app:server -b 0.0.0.0:8050 --workers 2
```

`app.server` is the underlying Flask instance, so any WSGI host
(Render, Railway, a VPS behind Nginx…) works unchanged.

**Deploying on a Hostinger VPS?** Follow the step-by-step beginner guide in
[`deploy/DEPLOY_HOSTINGER.md`](deploy/DEPLOY_HOSTINGER.md) — it includes a
ready-made systemd service and Nginx config.

## How the interactions fit together

All state lives in four `dcc.Store` components (see `app.py`), and **every**
visual reads through one function — `utils.filters.apply_filters` — so the
KPIs, charts, map and table can never disagree:

1. **Sidebar filters** (`store-filters`) narrow the dataset globally.
2. **Cross-filter** (`store-crossfilter`) is set by clicking chart elements.
   The chart that owns a selection keeps all its categories visible and dims
   the unselected ones (Power BI-style highlight); every other visual filters.
   Selections appear as chips under the navbar — click a chip (or the element
   again) to clear it.
3. **Search** (`store-search`) drives the Institutions table.
4. **Theme** (`store-theme`) switches CSS variables and the Plotly template.

## Customisation

* **Colours / branding** — edit the tokens at the top of `assets/styles.css`
  and their mirror in `utils/theme.py`.
* **Add a filter** — add one entry to `SIDEBAR_FILTERS` in `utils/filters.py`;
  the sidebar, store and filtering logic pick it up automatically.
* **Add a page** — drop a module in `pages/` that calls `dash.register_page`,
  then add it to `NAV_ITEMS` in `components/sidebar.py`.
* **Swap the dataset** — keep the column names produced by
  `utils/data_loader.py` (or adjust `COLUMN_MAP`) and delete
  `data/processed/` to rebuild the cache.

## Data notes

* Source: national EIIN institute registry (sheet **"All"**); the workbook's
  per-type sheets are subsets of it.
* Cleaning performed on load: whitespace trimming, typo fixes
  (`C0-EDUCATION` → `CO-EDUCATION`), friendly casing, leading-zero restore on
  mobile numbers, and a derived `division` column (from the GeoJSON).
* The map uses district spellings normalised to the dataset
  (Chattogram, Cumilla, Bogura, Jashore, …) — all 64 match 1:1.

## License

Internal analytics project. Verify the data licence with the registry
publisher before redistributing the dataset.

gunicorn>=21.2
