import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from engine import score_ipo, predict_listing_range, load_history, backtest_summary, REQUIRED_COLUMNS

st.set_page_config(page_title="IPO EDGE AI", page_icon="📈", layout="wide")
st.title("📈 IPO EDGE AI")
st.caption("GMP-free | Mainboard IPO | Listing-gain research assistant")

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "ipo_watchlist.csv"
HISTORY_PATH = DATA_DIR / "historical_ipo.csv"

st.info("Research tool only. Scores and price ranges are rule-based screening outputs, not guaranteed predictions or investment advice.")

def empty_df():
    return pd.DataFrame(columns=REQUIRED_COLUMNS)

def load_db():
    if "ipo_db" not in st.session_state:
        if DB_PATH.exists():
            try:
                st.session_state.ipo_db = pd.read_csv(DB_PATH)
            except Exception:
                st.session_state.ipo_db = empty_df()
        else:
            st.session_state.ipo_db = empty_df()
    return st.session_state.ipo_db

def save_db(df):
    st.session_state.ipo_db = df.copy()
    # Local persistence works during a running session; hosted filesystem may reset.
    try:
        df.to_csv(DB_PATH, index=False)
    except Exception:
        pass

db = load_db()

with st.sidebar:
    st.header("Portfolio settings")
    budget = st.number_input("Total IPO budget (₹)", min_value=1000, max_value=10000000, value=25000, step=1000)
    reserve_pct = st.slider("Cash reserve (%)", 0, 80, 30)
    st.metric("Deployable budget", f"₹{budget*(100-reserve_pct)/100:,.0f}")
    st.caption("Conservative default: one lot per IPO; do not exceed available capital.")
    st.divider()
    st.markdown("**Data sources**")
    st.markdown("- [NSE](https://www.nseindia.com/)")
    st.markdown("- [BSE](https://www.bseindia.com/)")
    st.markdown("- [SEBI](https://www.sebi.gov.in/)")
    st.markdown("- [Chittorgarh](https://www.chittorgarh.com/)")
    st.markdown("- [Screener](https://www.screener.in/)")
    st.caption("Use sources only in ways permitted by their terms. No GMP field is collected.")

tabs = st.tabs(["Dashboard", "Add / Update IPO", "Import CSV", "Backtesting", "Methodology"])

with tabs[0]:
    st.subheader("IPO watchlist")
    if db.empty:
        st.warning("No IPOs added yet. Use 'Add / Update IPO' or import a CSV.")
    else:
        results = []
        for _, row in db.iterrows():
            result = score_ipo(row.to_dict())
            price = predict_listing_range(row.to_dict(), result["score"])
            results.append({**row.to_dict(), **result, **price})
        view = pd.DataFrame(results)
        cols = [c for c in ["name", "issue_price", "lot_size", "total_score", "rating", "decision",
                            "bear_price", "base_price", "bull_price", "data_completeness"] if c in view.columns]
        st.dataframe(view[cols], use_container_width=True, hide_index=True)
        st.download_button("Download scored watchlist CSV", view.to_csv(index=False).encode("utf-8"),
                           "ipo_edge_scored_watchlist.csv", "text/csv")
        chosen = st.selectbox("Inspect an IPO", view["name"].astype(str).tolist())
        row = view[view["name"].astype(str) == chosen].iloc[0]
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Score", f'{row["total_score"]:.0f}/100')
        c2.metric("Rating", row["rating"])
        c3.metric("Decision", row["decision"])
        c4.metric("Data complete", f'{row["data_completeness"]:.0f}%')
        st.markdown("#### GMP-free scenario range")
        p1,p2,p3 = st.columns(3)
        p1.metric("Bear", f'₹{row["bear_price"]:,.2f}')
        p2.metric("Base", f'₹{row["base_price"]:,.2f}')
        p3.metric("Bull", f'₹{row["bull_price"]:,.2f}')
        st.caption(row["prediction_note"])
        st.markdown("#### Parameter breakdown")
        breakdown = row.get("breakdown", {})
        if isinstance(breakdown, dict) and breakdown:
            bdf = pd.DataFrame([{"Parameter": k, "Score": v} for k,v in breakdown.items()])
            st.plotly_chart(px.bar(bdf, x="Parameter", y="Score", title="Earned points by parameter"), use_container_width=True)
        st.markdown("#### Source / notes")
        st.write(row.get("source_notes", ""))
        st.write("Last updated:", row.get("updated_on", "Not supplied"))

with tabs[1]:
    st.subheader("Add or update a Mainboard IPO")
    st.caption("Enter verified data from official filings/exchange pages. Leave unknown fields blank; missing data lowers confidence.")
    with st.form("ipo_form"):
        name = st.text_input("Company / IPO name")
        issue_price = st.number_input("Final issue price (₹)", min_value=0.0, value=0.0, step=1.0)
        lot_size = st.number_input("Lot size (shares)", min_value=0, value=0, step=1)
        issue_size_cr = st.number_input("Issue size (₹ crore)", min_value=0.0, value=0.0, step=1.0)
        qib = st.number_input("QIB subscription (x)", min_value=0.0, value=0.0, step=0.1)
        nii = st.number_input("NII subscription (x)", min_value=0.0, value=0.0, step=0.1)
        retail = st.number_input("Retail subscription (x)", min_value=0.0, value=0.0, step=0.1)
        qib_day1 = st.number_input("QIB day-1 (x), optional", min_value=0.0, value=0.0, step=0.1)
        qib_day2 = st.number_input("QIB day-2 (x), optional", min_value=0.0, value=0.0, step=0.1)
        qib_day3 = st.number_input("QIB final (x), optional", min_value=0.0, value=0.0, step=0.1)
        nii_day1 = st.number_input("NII day-1 (x), optional", min_value=0.0, value=0.0, step=0.1)
        nii_day2 = st.number_input("NII day-2 (x), optional", min_value=0.0, value=0.0, step=0.1)
        nii_day3 = st.number_input("NII final (x), optional", min_value=0.0, value=0.0, step=0.1)
        anchor_quality = st.selectbox("Anchor investor quality", ["Unknown", "Weak / concentrated", "Mixed", "Strong diversified institutions"])
        fresh_pct = st.number_input("Fresh issue (% of issue)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
        valuation = st.selectbox("Valuation vs listed peers", ["Unknown", "Attractive", "In-line", "Expensive", "Very expensive"])
        financial = st.selectbox("Financial quality", ["Unknown", "Weak", "Average", "Good", "Strong"])
        market = st.selectbox("Market sentiment", ["Unknown", "Weak", "Neutral", "Positive", "Strong"])
        historical_comps = st.selectbox("Historical comparable IPO performance", ["Unknown", "Weak", "Mixed", "Positive", "Strong"])
        sector = st.text_input("Sector")
        source_notes = st.text_area("Source URLs / notes (record where each figure came from)")
        updated_on = st.date_input("Data as-of date")
        submitted = st.form_submit_button("Save IPO")
    if submitted:
        if not name.strip() or issue_price <= 0 or lot_size <= 0:
            st.error("Company name, issue price and lot size are required.")
        else:
            record = {
                "name": name.strip(), "issue_price": issue_price, "lot_size": lot_size,
                "issue_size_cr": issue_size_cr, "qib": qib, "nii": nii, "retail": retail,
                "qib_day1": qib_day1, "qib_day2": qib_day2, "qib_day3": qib_day3,
                "nii_day1": nii_day1, "nii_day2": nii_day2, "nii_day3": nii_day3,
                "anchor_quality": anchor_quality, "fresh_pct": fresh_pct,
                "valuation": valuation, "financial": financial, "market": market,
                "historical_comps": historical_comps, "sector": sector, "source_notes": source_notes, "updated_on": str(updated_on)
            }
            current = db[db["name"].astype(str).str.lower() != name.strip().lower()] if not db.empty else db
            updated = pd.concat([current, pd.DataFrame([record])], ignore_index=True)
            save_db(updated)
            st.success(f"{name} saved. Open Dashboard to see its score.")

with tabs[2]:
    st.subheader("Import data using CSV")
    st.write("Download the template, fill one row per IPO, then upload it.")
    template = empty_df()
    st.download_button("Download CSV template", template.to_csv(index=False).encode("utf-8"),
                       "ipo_edge_template.csv", "text/csv")
    uploaded = st.file_uploader("Upload IPO CSV", type=["csv"])
    if uploaded:
        try:
            incoming = pd.read_csv(uploaded)
            missing = [c for c in REQUIRED_COLUMNS if c not in incoming.columns]
            if missing:
                st.error("Missing required columns: " + ", ".join(missing))
            else:
                st.dataframe(incoming.head(10), use_container_width=True)
                if st.button("Merge imported IPOs"):
                    merged = pd.concat([db, incoming], ignore_index=True)
                    if "name" in merged.columns:
                        merged = merged.drop_duplicates(subset=["name"], keep="last")
                    save_db(merged)
                    st.success(f"Imported {len(incoming)} row(s).")
        except Exception as e:
            st.error(f"Could not read CSV: {e}")

with tabs[3]:
    st.subheader("Historical backtesting")
    st.write("Upload historical IPO data with issue_price, actual_listing_price, total_score and name.")
    hist = load_history(HISTORY_PATH)
    hist_upload = st.file_uploader("Upload historical IPO results CSV", type=["csv"], key="hist")
    if hist_upload:
        try:
            hist = pd.read_csv(hist_upload)
            st.dataframe(hist.head(10), use_container_width=True)
            if st.button("Analyze uploaded history"):
                summary = backtest_summary(hist)
                st.json(summary)
        except Exception as e:
            st.error(f"History file error: {e}")
    elif not hist.empty:
        st.dataframe(hist, use_container_width=True)
        st.json(backtest_summary(hist))
    else:
        st.info("No historical results file yet. Use the template in the project ZIP and add actual listing prices after listing.")

with tabs[4]:
    st.subheader("How the v1 model works")
    st.markdown("""
    **Important:** v1 is a transparent rule-based screening model, not a trained machine-learning model.

    - Subscription demand and momentum: 45 points
    - Anchor participation: 5 points
    - Issue supply / fresh issue mix: 10 points
    - Valuation: 10 points
    - Market sentiment: 10 points
    - Financial quality: 10 points
    - Historical comparable IPOs: 10 points
    - Data completeness affects confidence, not just the score.

    The bear/base/bull range is a conservative heuristic derived from the score. It is NOT a statistically calibrated probability interval until enough historical IPOs have been collected and backtested.

    **Data integrity:** record the source and as-of date for every update. Do not treat third-party summaries as official exchange data. No GMP/Kostak/subject-to-sauda data is used.
    """)
    st.markdown("### Important limitations")
    st.markdown("""
    - Exchange websites may change page structure or restrict automated requests.
    - This version uses manual entry and CSV import as reliable fallback.
    - Hosted app local files may reset; download your CSV backups regularly.
    - Never put passwords, broker credentials or API secrets in source code.
    """)

st.divider()
st.caption("IPO EDGE AI v1.0 • Educational research software • Not investment advice")
