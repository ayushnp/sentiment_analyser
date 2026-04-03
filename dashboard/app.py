# dashboard/app.py
import streamlit as st
import redis
import json
import pandas as pd
import time

# ── 1. Connect to Redis ──────────────────────────────────────────────
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

# ── 2. Page config ───────────────────────────────────────────────────
st.set_page_config(
    page_title="Live Sentiment Tracker",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Live Reddit Sentiment Tracker")
st.caption("Tracking r/technology — updates every 30 seconds")

# ── 3. Load data from Redis ──────────────────────────────────────────
def load_data():
    raw = r.lrange("sentiment_results", 0, 99)
    if not raw:
        return []
    return [json.loads(item) for item in raw]

# ── 4. Main dashboard loop ───────────────────────────────────────────
placeholder = st.empty()

while True:
    posts = load_data()

    with placeholder.container():

        if not posts:
            st.warning("No data yet — make sure the fetcher is running!")
        else:
            # ── Metrics row ──────────────────────────────────────────
            total = len(posts)
            positive = sum(1 for p in posts if p["label"] == "positive")
            negative = sum(1 for p in posts if p["label"] == "negative")
            neutral  = sum(1 for p in posts if p["label"] == "neutral")

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Posts", total)
            col2.metric("Positive", positive, f"{round(positive/total*100)}%")
            col3.metric("Negative", negative, f"{round(negative/total*100)}%")
            col4.metric("Neutral",  neutral,  f"{round(neutral/total*100)}%")

            st.divider()

            # ── Sentiment distribution chart ─────────────────────────
            col_chart, col_feed = st.columns([1, 2])

            with col_chart:
                st.subheader("Sentiment distribution")
                chart_data = pd.DataFrame({
                    "Sentiment": ["Positive", "Negative", "Neutral"],
                    "Count": [positive, negative, neutral]
                })
                st.bar_chart(
                    chart_data.set_index("Sentiment"),
                    color=["#22c55e"]
                )

            # ── Live post feed ────────────────────────────────────────
            with col_feed:
                st.subheader("Live post feed")
                for post in posts[:15]:
                    if post["label"] == "positive":
                        icon = "🟢"
                        color = "green"
                    elif post["label"] == "negative":
                        icon = "🔴"
                        color = "red"
                    else:
                        icon = "🟡"
                        color = "orange"

                    st.markdown(
                        f"{icon} :{color}[**{post['label'].upper()}**] "
                        f"({post['score']}) · *{post['time']}*  \n"
                        f"[{post['text'][:100]}...]({post['url']})"
                    )
                    st.divider()

    time.sleep(30)
    st.rerun()