# HIMS Doctor Dashboard

A Streamlit dashboard with a separate data backend, inspired by the charts and EDA in the supplied notebook. It expects a local SQLite database containing `patients` and `doctors` tables. The supplied database and notebook are not copied into this archive; the database has direct personal identifiers.

## Run

1. Install Python 3.10 or newer.
2. In this folder run `python -m venv .venv` and activate it.
3. Run `pip install -r requirements.txt`.
4. Copy your authorized HIMS database to this folder as `hims.db` (or enter its path in the app sidebar).
5. Run `streamlit run app.py`.

The app reads `patients` and `doctors`, and never displays direct patient identifiers. Do not publish or share a database containing identifiable health data.

## Sections and charts

- Dashboard: KPI cards, category distributions for gender, marital status, area, city, state, blood group, symptoms, condition, allergies, surgery history, and department; an India state distribution map; department/allergy sunburst; monthly and day-of-month registrations; and age-band funnel.
- Statistical EDA: numeric histograms and box plots, IQR outlier counts, descriptive numeric summaries, and categorical frequency charts/summary.
- Data overview: numeric summary. Department filter applies to all sections.

`backend.py` owns database loading, cleaning, metrics, and chart-ready aggregations. `app.py` owns the Streamlit interface.
# Doctor-s-EDA
