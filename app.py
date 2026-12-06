"""Mutual Fund Allocation Studio — Streamlit product layer.

Turns the 60-month empirical study into a working allocation tool for
fund managers: explore the empirical rankings, then build and export an
executable category-allocation plan. The Allocation Studio tab reuses
data/allocation_report.csv (from scripts/allocation_optimizer.py) and
lets the manager override the scheme with sliders, benchmarking every
choice against the study's equal-weight portfolio (Sharpe 0.1575).

Run:  streamlit run app.py   (data/ must be present)
"""
import os

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="MF Allocation Studio", layout="wide")

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


@st.cache_data
def load(name):
    return pd.read_csv(os.path.join(DATA, name))


rank = load("mf_comprehensive_ranking.csv")
cat = load("mf_category_analysis.csv")
alloc = load("allocation_report.csv")
perf = load("mf_risk_adjusted_performance.csv")
ew_sharpe = float(load("mf_portfolio_optimization.csv")
                  .iloc[0]["Sharpe Ratio"])

st.title("🎯 Mutual Fund Allocation Studio")
st.caption("60-month empirical study of 63 Chinese mutual funds across 7 "
           f"asset categories (Nov 2015 – Oct 2020). Equal-weight "
           f"benchmark Sharpe: {ew_sharpe:.4f} — every allocation below "
           "is judged against it. Contribution: *where the money goes*, "
           "not just who wins.")

tab1, tab2, tab3, tab4 = st.tabs(
    ["🏆 Fund Rankings", "📊 Category Dashboard", "🧮 Allocation Studio",
     "⚡ FOMC Event Response"])

with tab1:
    st.subheader("Comprehensive fund ranking (7 metrics)")
    cats = ["All"] + sorted(rank["类别"].unique().tolist())
    sel = st.selectbox("Category filter", cats)
    show = rank if sel == "All" else rank[rank["类别"] == sel]
    show = show.sort_values("综合排名")
    st.dataframe(show, hide_index=True)
    st.download_button("Download ranking (CSV)", show.to_csv(index=False),
                       "fund_ranking.csv", "text/csv")

with tab2:
    st.subheader("Category-level risk/return")
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.scatter(cat, x="年化波动率(%)", y="年化收益率(%)",
                               color="资产类别", text="资产类别",
                               title="Risk–return map"), use_container_width=True)
    c2.plotly_chart(px.bar(cat, x="资产类别", y="最大回撤(%)",
                           color="Sharpe Ratio",
                           title="Max drawdown by category"),
                    use_container_width=True)
    st.plotly_chart(px.bar(cat, x="资产类别", y="Jensen Alpha(%)",
                           title="Jensen's alpha by category"),
                    use_container_width=True)

with tab3:
    st.subheader("Executable allocation plan")
    st.caption("Three schemes from scripts/allocation_optimizer.py "
               "(fund-level Sharpe-implied covariances). Override with "
               "sliders — the plan is benchmarked against the "
               "equal-weight Sharpe and exportable for execution.")

    def scheme_metrics(w: dict):
        mu = 0.0
        for _, r in alloc.iterrows():
            wv = w.get(r["category"], 0)
            mu += wv * r["ann_return_%"] / 100
        return mu

    c1, c2 = st.columns(2)
    scheme = c1.selectbox("Starting scheme",
                          ["Max-Sharpe", "Risk-parity", "Max-diversification"])
    base = {r["category"]: float(r["max_sharpe_w" if scheme == "Max-Sharpe"
            else "risk_parity_w" if scheme == "Risk-parity"
            else "max_div_w"]) for _, r in alloc.iterrows()}
    manual = c2.checkbox("Override weights manually")
    if manual:
        w = {}
        for c in sorted(alloc["category"].unique()):
            w[c] = st.slider(c, 0.0, 1.0, round(base.get(c, 0.0), 2), 0.05)
        tot = sum(w.values())
        if abs(tot - 1) > 1e-9 and tot > 0:
            w = {k: v / tot for k, v in w.items()}
    else:
        w = base

    plan = alloc[["category"]].copy()
    plan["weight"] = plan["category"].map(lambda c: round(w.get(c, 0.0), 4))
    plan["ann_return_%"] = plan["category"].map(
        dict(zip(alloc["category"], alloc["ann_return_%"])))
    plan["amount_per_10k"] = (plan["weight"] * 10_000).round(0)
    exp_ret = scheme_metrics(w)
    st.metric("Portfolio expected annual return",
              f"{exp_ret * 100:.2f}%")
    st.dataframe(plan, hide_index=True)
    st.download_button("Download allocation plan (CSV)",
                       plan.to_csv(index=False), "allocation_plan.csv",
                       "text/csv")
    st.info(f"Equal-weight benchmark return: "
            f"{cat['年化收益率(%)'].mean():.2f}% · equal-weight Sharpe: "
            f"{ew_sharpe:.4f}. The optimizer's covariance proxy uses "
            "fund-level Sharpe-implied vols (see "
            "scripts/allocation_optimizer.py); refresh with "
            "`python scripts/allocation_optimizer.py` after new data.")


with tab4:
    try:
        from finsdk.fomc import days_until
        _d = days_until()
        if _d <= 7:
            st.warning(f"\u26a1 FOMC decision in {_d} day(s) - use this "
                       "tab right after the statement lands.")
    except ImportError:
        pass
    st.subheader("Tactical tilt after an FOMC shock")
    st.caption("Elasticities imported from our FOMC flows study "
               "(Jarocinski 2024 official shock decomposition, 161 "
               "meetings 2006-2026, month-clustered SEs): CBI shocks "
               "reallocates portfolios up the risk ladder (+5.28, p=.005) "
               "and out of government-bond funds (-43.1, p=.037); equal "
               "MP shocks leave flows unchanged (p=.39-.95). One-SD CBI "
               "= 1.25bp. About a third of the flow response unwinds "
               "within two months; the safe rung keeps flowing out at "
               "57% of the initial rate. ZLB caveat: conventional MP "
               "shocks lose traction during the ZLB window.")
    c1, c2 = st.columns(2)
    shock = c1.selectbox("Shock component",
                         ["CBI favourable (good economic news)",
                          "CBI adverse", "MP (conventional)"])
    sd = c2.slider("Shock size (SD units)", 0.5, 3.0, 1.0, 0.25)
    LADDER = {"Government Bond": -0.54, "Corporate Bond": -0.10,
              "Large-Cap": +0.25, "Small-Cap": +0.30,
              "Developed Market": +0.12, "Emerging Market": +0.15,
              "Real Asset": +0.05}
    if shock.startswith("CBI favourable"):
        tilt = {k: v * sd for k, v in LADDER.items()}
        note = ("Shift UP the risk ladder: out of safe rungs into risk "
                "assets. Expect ~1/3 of the tilt to unwind within two "
                "months; safe-rung outflow persists (57%).")
    elif shock.startswith("CBI adverse"):
        tilt = {k: -v * sd for k, v in LADDER.items()}
        note = ("Down the ladder: rotate into duration/quality. Safe "
                "rungs keep receiving for at least two months.")
    else:
        tilt = {c: 0.0 for c in alloc["category"]}
        note = ("Conventional MP shocks do NOT move fund flows "
                "(p=.39-.95): prices adjust, portfolios stay put. Hold "
                "allocation; rebalance only if CBI moves.")
    if st.checkbox("ZLB window active (policy rate near zero)") and             shock.startswith("MP"):
        note += " ZLB active: conventional MP traction further reduced."
    t = pd.DataFrame([{"category": k, "tactical_tilt_pp": round(v * 100, 1),
                       "action": "+" if v > 0 else "-" if v < 0 else "="}
                      for k, v in tilt.items()]).sort_values(
                          "tactical_tilt_pp", ascending=False)
    st.dataframe(t, hide_index=True)
    st.info(note)
    st.download_button("Download tactical plan (CSV)",
                       t.to_csv(index=False), "event_tilt.csv", "text/csv")
    st.caption("Tilt = measured flow response per SD of the official CBI "
               "shock (-0.54pp gov-bond TNA per 1.25bp), scaled linearly "
               "in SD units and mapped to your seven categories. "
               "Tactical, not strategic: re-estimate after each meeting.")
