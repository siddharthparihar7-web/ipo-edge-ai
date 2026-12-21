import pandas as pd
import streamlit as st
from ipo_feed import fetch_mainboard_ipos

st.set_page_config(page_title="IPO EDGE AI", page_icon="📈", layout="wide")
st.title("📈 IPO EDGE AI")
st.caption("Automatic Mainboard IPO discovery • GMP-free • No manual IPO entry")

st.info(
    "यह ऐप IPO Alerts API से Mainboard equity IPO अपने आप लाता है। "
    "यह निवेश सलाह या listing-gain की गारंटी नहीं देता। आवेदन से पहले महत्वपूर्ण "
    "जानकारी NSE/BSE और RHP से सत्यापित करें।"
)

with st.sidebar:
    st.header("Data settings")
    st.write("Source: IPO Alerts API")
    st.write("Refresh: हर 1 घंटे में cache refresh")
    if st.button("Refresh IPO data now", use_container_width=True):
        fetch_mainboard_ipos.clear()
        st.rerun()
    st.caption("GMP, Kostak और Subject-to-Sauda डेटा नहीं लिया जाता।")

with st.spinner("Mainboard IPOs अपने आप लोड हो रहे हैं..."):
    feed = fetch_mainboard_ipos()

ipos = feed.get("ipos", [])
if feed.get("partial"):
    st.warning(
        "API Key सेट नहीं है। Provider का public preview सीमित हो सकता है; "
        "इसलिए इसे पूरी IPO सूची न मानें। पूरी pagination के लिए IPO Alerts API key जोड़ें।"
    )
for error in feed.get("errors", []):
    st.error(f"डेटा प्राप्त करने में समस्या: {error}")

if not ipos:
    st.warning(
        "अभी API से IPO रिकॉर्ड उपलब्ध नहीं हुआ। Refresh करें या API Key सेटिंग जाँचें। "
        "इस ऐप में IPO की manual entry उपलब्ध नहीं है।"
    )
else:
    df = pd.DataFrame(ipos)
    status_source = df["status"] if "status" in df.columns else df["_feed_status"]
    labels = {"open": "Open", "upcoming": "Upcoming", "announced": "Announced"}
    df["Display status"] = status_source.astype(str).str.lower().map(labels).fillna(status_source.astype(str).str.title())

    c1, c2, c3 = st.columns(3)
    c1.metric("IPO records fetched", len(df))
    c2.metric("Open IPOs", int((df["Display status"] == "Open").sum()))
    c3.metric("Upcoming / Announced", int(df["Display status"].isin(["Upcoming", "Announced"]).sum()))

    statuses = ["All"] + sorted(df["Display status"].dropna().unique().tolist())
    selected_status = st.selectbox("Filter status", statuses)
    filtered = df if selected_status == "All" else df[df["Display status"] == selected_status]

    column_labels = {
        "name": "Company", "symbol": "Symbol", "Display status": "Status",
        "startDate": "Open date", "endDate": "Close date",
        "listingDate": "Listing date", "priceRange": "Price band",
        "minQty": "Lot size", "minAmount": "Minimum amount (₹)",
        "issueSize": "Issue size"
    }
    visible = [c for c in column_labels if c in filtered.columns]
    st.subheader("Automatically discovered Mainboard IPOs")
    st.dataframe(filtered[visible].rename(columns=column_labels), use_container_width=True, hide_index=True)

    choices = filtered.apply(
        lambda r: f"{r.get('name', 'IPO')} ({r.get('symbol', 'N/A')})", axis=1
    ).tolist()
    if choices:
        choice = st.selectbox("View IPO details", choices)
        row = filtered.iloc[choices.index(choice)].to_dict()
        st.divider()
        st.subheader(str(row.get("name", "IPO")))
        a, b, c = st.columns(3)
        a.metric("Price band", row.get("priceRange") or "Not available")
        b.metric("Lot size", str(row.get("minQty") or "Not available"))
        amount = row.get("minAmount")
        c.metric("Minimum investment", f"₹{amount:,.0f}" if isinstance(amount, (int, float)) else "Not available")

        subscription = row.get("subscription") or {}
        if isinstance(subscription, dict) and subscription.get("timesSubscribed") is not None:
            st.metric("Overall subscription", f"{float(subscription['timesSubscribed']):.2f}x")
        else:
            st.write("Overall subscription: अभी उपलब्ध नहीं।")

        if row.get("about"):
            st.markdown("**Company overview**")
            st.write(row["about"])

        left, right = st.columns(2)
        with left:
            st.markdown("**Reported strengths**")
            for item in row.get("strengths") or []:
                st.write(f"• {item}")
            if not row.get("strengths"):
                st.write("Not available")
        with right:
            st.markdown("**Reported risks**")
            for item in row.get("risks") or []:
                st.write(f"• {item}")
            if not row.get("risks"):
                st.write("Not available")

        links = [
            ("NSE information", row.get("nseInfoUrl")),
            ("IPO information", row.get("infoUrl")),
            ("Prospectus / RHP", row.get("prospectusUrl"))
        ]
        st.markdown("**Source documents**")
        has_link = False
        for label, url in links:
            if isinstance(url, str) and url.startswith("https://"):
                st.markdown(f"- [{label}]({url})")
                has_link = True
        if not has_link:
            st.write("Source links not supplied by provider.")

    st.download_button(
        "Download IPO list (CSV)",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="ipo_edge_mainboard_feed.csv",
        mime="text/csv"
    )

st.divider()
st.subheader("Data source and limitations")
st.markdown(
    "- Data provider: [IPO Alerts](https://ipoalerts.in/), an independent third-party aggregator, not NSE/BSE/SEBI.\n"
    "- Mainboard equity IPOs only.\n"
    "- GMP, Kostak and Subject-to-Sauda are intentionally excluded.\n"
    "- Overall subscription is shown only when supplied; category-wise QIB/NII/Retail values are not invented.\n"
    "- Missing fields are shown as unavailable.\n"
    "- Provider plan limits, delays and incomplete fields may apply.\n"
    "- Verify details against exchange disclosures and the RHP before investing."
)
st.caption("IPO EDGE AI • Automatic data feed • No manual IPO entry")
