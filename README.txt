# SheetLens 📊

**Turn your sales spreadsheet into a clear business dashboard.**

A free, open-source Streamlit app that turns a messy Excel/CSV sales file into a clean, printable business-performance dashboard, built for small and medium businesses. No sign-up, no setup.



## What it does

- **Upload** `.xlsx`, `.xls` or `.csv` sales data.
- **Auto-cleans** messy data: fixes types, handles blanks, keeps phone/ID/code columns as text (never summed), and flags extreme outliers (with an option to exclude them).
- **Map your columns**: every field can use any column, so it adapts to datasets with or without age, gender, customer name or cost.
- **Choose your KPIs**, including your own calculations (× ÷ + −). Revenue is derived from price × quantity when no revenue column exists.
- **YoY / MoM arrows**: 2+ years of data → year-over-year; one year → month-over-month (money KPIs only).
- **Three analysis pages**: Overview (trend, top months, weekday/weekend), Product & Customer (top products, age groups, customers), Location.
- **Your look**: company name and logo, colour palettes (or your own six colours), three KPI card templates with animated icons.
- **Collapsible controls** and one-click **A4 landscape PDF** (Print → Save as PDF).

## Quick start

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
pip install -r requirements.txt
streamlit run app.py
```

Works on Streamlit 1.32+.

## Data format tips

Works best with a date column, an amount (or price and quantity), and a product and/or customer column. Region/state, category, age and gender are optional and unlock extra charts.

## Privacy

Your file is processed in memory during your session and is not stored or shared by the app. Don't commit real business data to this repository.

## Deploy free (Streamlit Community Cloud)

1. Push this repo to GitHub (`app.py`, `requirements.txt`, `.streamlit/config.toml`).
2. Go to share.streamlit.io, sign in with GitHub, click **Create app**.
3. Choose the repo, branch `main`, main file `app.py`, then **Deploy**.

The local "Deploy" button disappears automatically on the deployed app. Free apps may sleep when idle and wake on the next visit.

## Project structure

```
Dashboard.py              # the app
requirements.txt
.streamlit/config.toml
sample_data/        
```

## Roadmap:

- [o] Sample dataset and screenshots
## Expected features are:
- [ ] Regression / forecasting module
- [ ] Chatbot that explains the dashboard
- [ ] Downloadable report


## Author

Built by **John_D_Data Alchemist**. Feedback and pull requests welcome.

