import streamlit as st
import pandas as pd
from datetime import datetime
from mbpe_bot import get_live_matches, analyze_trade, SIMULATOR_MODE

st.set_page_config(
    page_title="MBPE-70 Pro Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .metric-box { 
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        margin: 10px 0;
    }
    .signal-box {
        background: #1a1a1a;
        border-left: 4px solid #00ff00;
        padding: 15px;
        border-radius: 5px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    st.title("⚡ MBPE-70 PRO DASHBOARD")
with col2:
    st.metric("Status", "🟢 ACTIVE" if not SIMULATOR_MODE else "🟡 SIMULATOR")
with col3:
    st.metric("Last Update", datetime.now().strftime("%H:%M:%S"))

st.markdown("---")

matches = get_live_matches()
signals = []
all_matches_data = []

for match in matches:
    trade = analyze_trade(match)
    all_matches_data.append({
        "Match": match["name"],
        "Minute": match["minute"],
        "Possession %": match["possession"],
        "xG Diff": match["xg_diff"],
        "Retail Odds": match["retail"],
        "Exchange Odds": match["exchange"],
        "Sentiment": match["sentiment"],
        "Fatigue": match["fatigue"]
    })
    if trade:
        signals.append({
            "Match": match["name"],
            "Market": trade["market"],
            "Entry Odds": trade["entry"],
            "Exit Odds": trade["exit"],
            "Alpha %": f"{trade['alpha']*100:.0f}%",
            "Score": trade["score"]
        })

col1, col2 = st.columns([1, 3])
with col1:
    st.metric("Active Signals", len(signals))
with col2:
    st.metric("Total Matches", len(matches))

st.markdown("---")

if signals:
    st.subheader("🟢 ACTIVE TRADE SIGNALS")
    signals_df = pd.DataFrame(signals)
    st.dataframe(signals_df, use_container_width=True, hide_index=True)
else:
    st.info("⏳ Waiting for trade signals...")

st.markdown("---")

st.subheader("📊 All Matches")
if all_matches_data:
    matches_df = pd.DataFrame(all_matches_data)
    st.dataframe(matches_df, use_container_width=True, hide_index=True)

st.markdown("---")
st.caption("MBPE-70 Pro | Automated Trading System | © 2026 | For Educational Purposes Only")