# IPO EDGE AI v1.0

GMP-free Mainboard IPO listing-gain research dashboard.

## What is included
- Streamlit web dashboard
- Manual IPO entry
- CSV import/export
- Transparent 100-point rule-based score
- Bear/Base/Bull scenario calculator
- Historical listing-return backtesting summary
- No GMP, Kostak or Subject-to-Sauda data

## Run locally
1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Install dependencies:
   `pip install -r requirements.txt`
4. Run:
   `streamlit run app.py`

## Deploy free with Streamlit Community Cloud
1. Create/sign in to GitHub.
2. Create a new repository, e.g. `ipo-edge-ai`.
3. Upload all files from this folder to the repository root.
4. Visit https://share.streamlit.io and sign in.
5. Select **Create app**, choose your repository, branch `main`, and file `app.py`.
6. Click Deploy.

Official instructions:
https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy

## Data workflow (semi-automatic)
This v1 deliberately uses manual entry + CSV import. For each field, record the source URL and as-of date in `source_notes` and `updated_on`.
Preferred source order:
1. NSE/BSE exchange disclosures and issue pages
2. SEBI filings / RHP / DRHP
3. Registrar / issuer disclosures
4. Reputable financial portals as cross-checks

Do not bypass logins, CAPTCHAs, rate limits or site restrictions. Add automatic connectors only where the source provides an allowed public API/feed or otherwise permits access.

## CSV import columns
Use the CSV template downloaded from the app. Required columns:
`name, issue_price, lot_size, issue_size_cr, qib, nii, retail, qib_day1, qib_day2, qib_day3, nii_day1, nii_day2, nii_day3, anchor_quality, fresh_pct, valuation, financial, market, sector, source_notes, updated_on`

Accepted categorical values:
- `anchor_quality`: `Unknown`, `Weak / concentrated`, `Mixed`, `Strong diversified institutions`
- `valuation`: `Unknown`, `Attractive`, `In-line`, `Expensive`, `Very expensive`
- `financial`: `Unknown`, `Weak`, `Average`, `Good`, `Strong`
- `market`: `Unknown`, `Weak`, `Neutral`, `Positive`, `Strong`
- `historical_comps`: `Unknown`, `Weak`, `Mixed`, `Positive`, `Strong`

## Historical backtesting CSV
At minimum include:
`name, issue_price, actual_listing_price`
Optional:
`total_score`
The app calculates positive-listing rate, average/median listing return and score-band average returns.

## Important limitations
- Scores are heuristic and provisional, not validated predictors.
- Bear/Base/Bull outputs are illustrative scenario bands, not statistical confidence intervals.
- Do not call a high score a high probability until the model is calibrated on a sufficiently large, representative historical sample and tested out-of-sample.
- Streamlit Community Cloud local storage may reset/redeploy. Download CSV backups regularly. For durable multi-user storage, add a supported database in a later version.
- This is not investment advice.
