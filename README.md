# IPO EDGE AI v2.0

Automatic, GMP-free Mainboard IPO discovery dashboard built with Streamlit.

## Features
- Automatically fetches Mainboard equity IPO records from IPO Alerts API.
- Displays open, upcoming and announced IPOs.
- Shows available issue dates, price band, lot size, minimum amount, issue size, overall subscription, company overview, reported strengths/risks and source links.
- No manual IPO entry or CSV upload workflow.
- Does not request or display GMP, Kostak or Subject-to-Sauda.
- Does not fabricate category-wise subscription, valuation scores, financial scores or listing price predictions when the feed does not supply supporting data.

## API setup
The app uses the independent third-party IPO Alerts API: https://ipoalerts.in/

To configure an API key, add it to Streamlit Community Cloud app secrets:

```toml
IPOALERTS_API_KEY = "paste_your_key_here"
```

Never commit an API key to GitHub or paste it into source code. The app reads the key from Streamlit secrets or the `IPOALERTS_API_KEY` environment variable. The request intentionally omits the provider's GMP inclusion parameter. Provider plan limits and API availability may apply. Without a key, the provider may return only a limited preview; the dashboard labels this as partial.

## Run locally
1. Install Python 3.10+.
2. Run `pip install -r requirements.txt`.
3. Optional: set `IPOALERTS_API_KEY` as an environment variable.
4. Run `streamlit run app.py`.

## Deploy
Deploy this repository on Streamlit Community Cloud with `app.py` as the entry point.

## Data limitations
- IPO Alerts is an independent third-party aggregator, not NSE, BSE or SEBI.
- Verify issue dates, price band, lot size and other important details against exchange disclosures and the RHP before investing.
- The provider may have rate limits, delays or incomplete fields. Missing values are shown as unavailable rather than guessed.
- Overall subscription is shown only when supplied; category-wise QIB/NII/Retail figures are not invented.
- No listing-gain probability or target price is produced. The old heuristic scoring engine is no longer used by the v2 dashboard.
- This application is for research and education, not investment advice.
