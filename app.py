"""
Pinecrest Outdoor - PPC Search Term Review (web page)
Run:  .\.venv\Scripts\python.exe -m streamlit run app.py
Reuses ppc_review.py - the rules and AI logic are not changed.
"""
import contextlib
import io
import os

import pandas as pd
import streamlit as st

import ppc_review as ppc

st.set_page_config(page_title="Pinecrest PPC Review", page_icon="⛺", layout="wide")
st.title("⛺ Pinecrest Outdoor - Weekly PPC Search Term Review")
st.write("Upload this week's Google Ads search term report (CSV) and click **Run review**.")

uploaded = st.file_uploader("Search term report (.csv)", type="csv")
use_ai = st.checkbox("Use AI (Groq) to check terms and write reasons", value=True)

# ---------------------------------------------------------------- run
if uploaded is not None and st.button("Run review", type="primary"):
    os.makedirs("data", exist_ok=True)
    path = os.path.join("data", uploaded.name)
    with open(path, "wb") as f:
        f.write(uploaded.getbuffer())

    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        ppc.load_env_file()
        os.environ["AI_PROVIDER"] = "groq" if use_ai else "none"
        cfg = ppc.load_config()
        try:
            rows = ppc.load_report(path)
        except SystemExit as e:  # wrong columns in the file
            st.error(str(e))
            st.stop()
        print(f"Loaded {len(rows)} search terms from {uploaded.name}")
        for r in rows:
            r["decision"], r["reason"] = ppc.apply_rules(r, cfg)
        with st.spinner("Reviewing search terms..."):
            rows = ppc.ai_review(rows)
        files = ppc.write_outputs(rows, path) if rows else []

    st.session_state["result"] = (rows, files, log.getvalue())

# ---------------------------------------------------------------- show
if "result" in st.session_state:
    rows, files, log_text = st.session_state["result"]

    if not rows:
        st.error("No search terms found in this file.")
        st.stop()
    if "AI step skipped" in log_text or "No GROQ_API_KEY" in log_text:
        st.warning("AI was not used this time. Decisions come from the rules only. See the run log below.")

    df = pd.DataFrame(rows)
    df["Decided by"] = df["source"].fillna("Rules") if "source" in df.columns else "Rules"
    blocked_cost = df.loc[df["decision"] == "NEGATIVE", "cost"].sum()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🚫 Block", int((df["decision"] == "NEGATIVE").sum()))
    c2.metric("✅ Add", int((df["decision"] == "ADD").sum()))
    c3.metric("👀 Watch", int((df["decision"] == "WATCH").sum()))
    c4.metric("Spend on blocked terms", f"${blocked_cost:,.2f}",
              help=f"About ${blocked_cost * 52:,.0f} per year if this pattern continues")

    columns = {"term": "Search term", "campaign": "Campaign", "clicks": "Clicks",
               "cost": "Cost ($)", "conversions": "Conversions", "value": "Sales ($)",
               "roas": "Return (x)", "Decided by": "Decision by", "reason": "Reason (AI-written)"}
    sections = [("NEGATIVE", "🚫 Block (negative keywords)"),
                ("ADD", "✅ Add (new keywords)"),
                ("WATCH", "👀 Watch (check again next week)")]
    for label, title in sections:
        part = df[df["decision"] == label]
        st.subheader(f"{title} - {len(part)}")
        if part.empty:
            st.caption("None this week.")
        else:
                        st.dataframe(
                part[list(columns)].rename(columns=columns),
                hide_index=True,
                use_container_width=True,
                column_config={
                    "Cost ($)": st.column_config.NumberColumn(format="$%.2f"),
                    "Sales ($)": st.column_config.NumberColumn(format="$%.2f"),
                    "Return (x)": st.column_config.NumberColumn(format="%.1fx"),
                    "Reason (AI-written)": st.column_config.TextColumn(width="large"),
                },
            )

    st.subheader("⬇️ Download")
    labels = ["Full review", "Negative keywords (for Google Ads Editor)",
              "New keywords (for Google Ads Editor)"]
    for label, p in zip(labels, files):
        with open(p, "rb") as f:
            st.download_button(label, f.read(), file_name=os.path.basename(p),
                               mime="text/csv", key=p)

    with st.expander("Run log"):
        st.code(log_text or "(empty)")