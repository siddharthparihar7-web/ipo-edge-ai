import pandas as pd
from pathlib import Path

REQUIRED_COLUMNS = [
    "name", "issue_price", "lot_size", "issue_size_cr", "qib", "nii", "retail",
    "qib_day1", "qib_day2", "qib_day3", "nii_day1", "nii_day2", "nii_day3",
    "anchor_quality", "fresh_pct", "valuation", "financial", "market",
    "historical_comps", "sector", "source_notes", "updated_on"
]

def num(row, key, default=None):
    try:
        value = row.get(key, default)
        if value is None or pd.isna(value) or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default

def capped_score(value, bands, max_points):
    if value is None:
        return 0.0
    for threshold, points in bands:
        if value < threshold:
            return max_points * points
    return max_points

def momentum_points(day1, day2, day3, final_value, max_points):
    # Momentum compares available subscription snapshots. Missing snapshots earn no momentum points.
    vals = [num({"v": day1}, "v"), num({"v": day2}, "v"), num({"v": day3}, "v")]
    vals = [v for v in vals if v is not None and v > 0]
    final = num({"v": final_value}, "v")
    if len(vals) < 2 or final is None or final <= 0:
        return 0.0
    first = vals[0]
    growth = final / first if first > 0 else 1
    if growth >= 10: return max_points
    if growth >= 5: return max_points * 0.85
    if growth >= 2: return max_points * 0.65
    if growth >= 1.2: return max_points * 0.45
    if growth >= 1: return max_points * 0.25
    return 0.0

def score_ipo(row):
    # Transparent provisional thresholds. Calibrate with actual historical data.
    breakdown = {}
    qib = num(row, "qib")
    nii = num(row, "nii")
    retail = num(row, "retail")

    breakdown["QIB demand"] = capped_score(qib, [(0.5,0.05),(1,0.20),(2,0.40),(5,0.65),(10,0.85)], 18)
    breakdown["QIB momentum"] = momentum_points(row.get("qib_day1"), row.get("qib_day2"), row.get("qib_day3"), qib, 7)
    breakdown["NII demand"] = capped_score(nii, [(0.5,0.05),(1,0.20),(2,0.40),(5,0.65),(10,0.85)], 10)
    breakdown["NII momentum"] = momentum_points(row.get("nii_day1"), row.get("nii_day2"), row.get("nii_day3"), nii, 5)
    breakdown["Retail demand"] = capped_score(retail, [(0.5,0.10),(1,0.35),(2,0.60),(5,0.85)], 5)

    anchor_map = {"Unknown":0, "Weak / concentrated":1, "Mixed":3, "Strong diversified institutions":5}
    breakdown["Anchor quality"] = anchor_map.get(str(row.get("anchor_quality","Unknown")), 0)

    fresh = num(row, "fresh_pct")
    if fresh is None:
        breakdown["Issue structure"] = 0
    elif fresh >= 50:
        breakdown["Issue structure"] = 10
    elif fresh >= 20:
        breakdown["Issue structure"] = 8
    else:
        breakdown["Issue structure"] = 6

    valuation_map = {"Unknown":0, "Attractive":10, "In-line":7, "Expensive":3, "Very expensive":0}
    financial_map = {"Unknown":0, "Weak":0, "Average":5, "Good":8, "Strong":10}
    market_map = {"Unknown":0, "Weak":0, "Neutral":5, "Positive":8, "Strong":10}
    comps_map = {"Unknown":0, "Weak":0, "Mixed":4, "Positive":7, "Strong":10}
    breakdown["Valuation"] = valuation_map.get(str(row.get("valuation","Unknown")), 0)
    breakdown["Financial quality"] = financial_map.get(str(row.get("financial","Unknown")), 0)
    breakdown["Market sentiment"] = market_map.get(str(row.get("market","Unknown")), 0)
    breakdown["Historical comparables"] = comps_map.get(str(row.get("historical_comps","Unknown")), 0)

    raw_score = sum(breakdown.values())
    required_for_complete = ["issue_price","lot_size","qib","nii","retail","anchor_quality","fresh_pct","valuation","financial","market","historical_comps","updated_on","source_notes"]
    known = sum(1 for k in required_for_complete if row.get(k) is not None and str(row.get(k)).strip() not in ("","nan","Unknown"))
    completeness = 100 * known / len(required_for_complete)

    score = raw_score
    if completeness < 60:
        rating, decision = "Insufficient data", "WAIT – DATA"
    elif score >= 80 and qib is not None and qib >= 2 and breakdown["Financial quality"] >= 5 and breakdown["Valuation"] >= 7:
        rating, decision = "Strong watchlist", "REVIEW TO APPLY"
    elif score >= 65:
        rating, decision = "Moderate", "WAIT / REVIEW"
    else:
        rating, decision = "Weak", "AVOID"

    return {"total_score": round(score,1), "rating": rating, "decision": decision,
            "data_completeness": round(completeness,1), "breakdown": breakdown}

def predict_listing_range(row, score):
    issue = num(row, "issue_price")
    if issue is None or issue <= 0:
        return {"bear_price": None, "base_price": None, "bull_price": None,
                "prediction_note": "Enter a valid issue price."}
    # v1 scenario mapping is deliberately broad and explicitly uncalibrated.
    # Score-based uplift is not a probability or a validated expected return.
    if score >= 80:
        bear, base, bull = -0.08, 0.04, 0.12
    elif score >= 65:
        bear, base, bull = -0.12, 0.01, 0.09
    elif score >= 50:
        bear, base, bull = -0.18, -0.04, 0.06
    else:
        bear, base, bull = -0.25, -0.10, 0.02
    return {
        "bear_price": round(issue*(1+bear),2),
        "base_price": round(issue*(1+base),2),
        "bull_price": round(issue*(1+bull),2),
        "prediction_note": "Illustrative v1 score-based scenarios only. Not statistically calibrated; do not interpret as a probability or price target."
    }

def load_history(path):
    p = Path(path)
    if not p.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(p)
    except Exception:
        return pd.DataFrame()

def backtest_summary(df):
    required = {"issue_price","actual_listing_price"}
    if not required.issubset(df.columns):
        return {"error":"Required columns: issue_price, actual_listing_price"}
    data = df.copy()
    data["issue_price"] = pd.to_numeric(data["issue_price"], errors="coerce")
    data["actual_listing_price"] = pd.to_numeric(data["actual_listing_price"], errors="coerce")
    data = data.dropna(subset=["issue_price","actual_listing_price"])
    if data.empty:
        return {"error":"No valid rows"}
    data["actual_return_pct"] = (data["actual_listing_price"]/data["issue_price"]-1)*100
    result = {
        "sample_size": int(len(data)),
        "positive_listing_rate_pct": round(float((data["actual_return_pct"]>0).mean()*100),2),
        "average_listing_return_pct": round(float(data["actual_return_pct"].mean()),2),
        "median_listing_return_pct": round(float(data["actual_return_pct"].median()),2),
        "negative_listing_rate_pct": round(float((data["actual_return_pct"]<0).mean()*100),2)
    }
    if "total_score" in data.columns:
        scores = pd.to_numeric(data["total_score"], errors="coerce")
        data["score_band"] = pd.cut(scores, bins=[-1,49,64,79,100], labels=["0-49","50-64","65-79","80-100"])
        result["returns_by_score_band"] = data.groupby("score_band", observed=False)["actual_return_pct"].mean().round(2).dropna().to_dict()
    return result
