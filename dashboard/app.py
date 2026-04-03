# dashboard/app.py
import streamlit as st
import redis
import json
import pandas as pd
import time
import requests
from datetime import datetime
from collections import Counter

# ── Page config ──────────────────────────────────────────────────────
st.set_page_config(
    page_title="Sentiment Radar",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ───────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;600;800&display=swap');

* { font-family: 'Syne', sans-serif; }
code, .mono { font-family: 'Space Mono', monospace; }

/* Dark background */
.stApp {
    background: #0a0a0f;
    color: #e8e8f0;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0f0f1a !important;
    border-right: 1px solid #1e1e2e;
}

/* Hide default streamlit elements */
#MainMenu, footer, header { visibility: hidden; }

/* Metric cards */
[data-testid="stMetric"] {
    background: #0f0f1a;
    border: 1px solid #1e1e2e;
    border-radius: 12px;
    padding: 20px !important;
    transition: border-color 0.2s;
}
[data-testid="stMetric"]:hover { border-color: #3b3b5c; }
[data-testid="stMetricLabel"] { color: #6b6b8a !important; font-size: 11px !important; letter-spacing: 2px; text-transform: uppercase; }
[data-testid="stMetricValue"] { color: #e8e8f0 !important; font-size: 28px !important; font-weight: 800; }
[data-testid="stMetricDelta"] { font-size: 12px !important; }

/* Post cards */
.post-card {
    background: #0f0f1a;
    border: 1px solid #1e1e2e;
    border-radius: 12px;
    padding: 16px 20px;
    margin-bottom: 10px;
    transition: all 0.2s;
    position: relative;
    overflow: hidden;
}
.post-card:hover { border-color: #3b3b5c; transform: translateX(2px); }
.post-card::before {
    content: '';
    position: absolute;
    left: 0; top: 0; bottom: 0;
    width: 3px;
    border-radius: 3px 0 0 3px;
}
.post-card.positive::before { background: #22c55e; }
.post-card.negative::before { background: #ef4444; }
.post-card.neutral::before  { background: #f59e0b; }

.post-label {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 99px;
    display: inline-block;
    margin-bottom: 8px;
}
.label-positive { background: #14532d; color: #22c55e; }
.label-negative { background: #450a0a; color: #ef4444; }
.label-neutral  { background: #451a03; color: #f59e0b; }

.post-text {
    color: #c8c8d8;
    font-size: 14px;
    line-height: 1.6;
    margin-bottom: 8px;
}
.post-meta {
    font-family: 'Space Mono', monospace;
    font-size: 10px;
    color: #4b4b6a;
    display: flex;
    gap: 16px;
}
.post-score {
    font-family: 'Space Mono', monospace;
    font-size: 11px;
    color: #6b6b8a;
    float: right;
}

/* Section headers */
.section-header {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: #4b4b6a;
    margin-bottom: 16px;
    padding-bottom: 8px;
    border-bottom: 1px solid #1e1e2e;
}

/* Live indicator */
.live-dot {
    display: inline-block;
    width: 8px; height: 8px;
    background: #22c55e;
    border-radius: 50%;
    margin-right: 6px;
    animation: pulse 2s infinite;
}
@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.3; }
}

/* Big title */
.big-title {
    font-size: 42px;
    font-weight: 800;
    letter-spacing: -1px;
    line-height: 1;
    margin-bottom: 4px;
}
.sub-title {
    font-size: 13px;
    color: #4b4b6a;
    font-family: 'Space Mono', monospace;
    letter-spacing: 1px;
}

/* Divider */
hr { border-color: #1e1e2e !important; }

/* Input styling */
.stTextInput input {
    background: #0f0f1a !important;
    border: 1px solid #1e1e2e !important;
    color: #e8e8f0 !important;
    border-radius: 8px !important;
}
.stTextInput input:focus {
    border-color: #3b3b5c !important;
    box-shadow: none !important;
}

/* Button */
.stButton button {
    background: #e8e8f0 !important;
    color: #0a0a0f !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    letter-spacing: 1px !important;
    font-size: 12px !important;
    padding: 10px 24px !important;
    transition: opacity 0.2s !important;
}
.stButton button:hover { opacity: 0.85 !important; }

/* Selectbox */
.stSelectbox select, [data-baseweb="select"] {
    background: #0f0f1a !important;
    border-color: #1e1e2e !important;
    color: #e8e8f0 !important;
}

/* Chart */
[data-testid="stVegaLiteChart"] { background: transparent !important; }

/* Scrollbar */
::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-track { background: #0a0a0f; }
::-webkit-scrollbar-thumb { background: #1e1e2e; border-radius: 2px; }
</style>
""", unsafe_allow_html=True)

# ── Redis connection ─────────────────────────────────────────────────
r = redis.Redis(host="localhost", port=6379, decode_responses=True)
API_URL = "http://localhost:8000"

# ── Session state ────────────────────────────────────────────────────
if "subreddit" not in st.session_state:
    st.session_state.subreddit = "technology"
if "tracking" not in st.session_state:
    st.session_state.tracking = False
if "manual_text" not in st.session_state:
    st.session_state.manual_text = ""

# ── Sidebar ──────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding: 8px 0 24px'>
        <div style='font-size:22px; font-weight:800; letter-spacing:-0.5px'>Sentiment<br>Radar</div>
        <div style='font-size:10px; color:#4b4b6a; font-family:monospace; margin-top:4px'>POWERED BY DISTILBERT</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-header">Target subreddit</div>', unsafe_allow_html=True)

    # Popular subreddits quick select
    popular = ["technology", "stocks", "worldnews", "science", "gaming", "movies", "custom..."]
    selected = st.selectbox("Quick select", popular, label_visibility="collapsed")

    if selected == "custom...":
        custom = st.text_input("Enter subreddit name", placeholder="e.g. apple")
        if custom:
            st.session_state.subreddit = custom.strip().lower().replace("r/", "")
    else:
        st.session_state.subreddit = selected

    st.markdown(f"""
    <div style='background:#0a0a0f; border:1px solid #1e1e2e; border-radius:8px;
                padding:10px 14px; margin:12px 0; font-family:monospace; font-size:12px; color:#6b6b8a'>
        r/{st.session_state.subreddit}
    </div>
    """, unsafe_allow_html=True)

    if st.button("START TRACKING", use_container_width=True):
        st.session_state.tracking = True
        r.set("target_subreddit", st.session_state.subreddit)
        r.delete("sentiment_results")
        st.rerun()

    st.markdown("---")

    # Manual test
    st.markdown('<div class="section-header">Test any text</div>', unsafe_allow_html=True)
    manual_input = st.text_input("", placeholder="Type any sentence...", label_visibility="collapsed")

    if st.button("ANALYSE", use_container_width=True) and manual_input:
        try:
            resp = requests.post(f"{API_URL}/predict", json={"text": manual_input}, timeout=5)
            res = resp.json()
            color = "#22c55e" if res["label"] == "positive" else "#ef4444" if res["label"] == "negative" else "#f59e0b"
            st.markdown(f"""
            <div style='background:#0f0f1a; border:1px solid #1e1e2e; border-radius:8px;
                        padding:14px; margin-top:8px; text-align:center'>
                <div style='font-size:20px; font-weight:800; color:{color}'>{res["label"].upper()}</div>
                <div style='font-family:monospace; font-size:11px; color:#4b4b6a; margin-top:4px'>
                    confidence: {res["score"]}
                </div>
                <div style='font-family:monospace; font-size:10px; color:#3b3b5c; margin-top:2px'>
                    {res["latency_ms"]}ms
                </div>
            </div>
            """, unsafe_allow_html=True)
        except:
            st.error("API not running!")

    st.markdown("---")

    # API status
    st.markdown('<div class="section-header">System status</div>', unsafe_allow_html=True)
    try:
        health = requests.get(f"{API_URL}/health", timeout=2).json()
        st.markdown('<span class="live-dot"></span><span style="font-size:12px;color:#22c55e">API online</span>', unsafe_allow_html=True)
    except:
        st.markdown('<span style="font-size:12px;color:#ef4444">● API offline</span>', unsafe_allow_html=True)

    try:
        r.ping()
        st.markdown('<span class="live-dot"></span><span style="font-size:12px;color:#22c55e">Redis online</span>', unsafe_allow_html=True)
    except:
        st.markdown('<span style="font-size:12px;color:#ef4444">● Redis offline</span>', unsafe_allow_html=True)

# ── Main content ─────────────────────────────────────────────────────
def load_posts():
    raw = r.lrange("sentiment_results", 0, 99)
    if not raw:
        return []
    return [json.loads(item) for item in raw]

# Header
col_title, col_live = st.columns([4, 1])
with col_title:
    st.markdown(f"""
    <div class="big-title">r/{st.session_state.subreddit}</div>
    <div class="sub-title">LIVE SENTIMENT ANALYSIS · DISTILBERT MODEL</div>
    """, unsafe_allow_html=True)
with col_live:
    now = datetime.now().strftime("%H:%M:%S")
    st.markdown(f"""
    <div style='text-align:right; padding-top:8px'>
        <span class="live-dot"></span>
        <span style='font-family:monospace; font-size:11px; color:#4b4b6a'>LIVE · {now}</span>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

# Load data
posts = load_posts()

if not posts:
    st.markdown("""
    <div style='text-align:center; padding:80px 0; color:#3b3b5c'>
        <div style='font-size:48px; margin-bottom:16px'>◎</div>
        <div style='font-size:16px; font-weight:600; margin-bottom:8px'>No data yet</div>
        <div style='font-family:monospace; font-size:12px'>
            Make sure the fetcher is running:<br>
            <span style='color:#4b4b6a'>python -m stream.fetcher</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    # ── Metrics ──────────────────────────────────────────────────────
    total    = len(posts)
    positive = sum(1 for p in posts if p["label"] == "positive")
    negative = sum(1 for p in posts if p["label"] == "negative")
    neutral  = sum(1 for p in posts if p["label"] == "neutral")
    avg_score = round(sum(p["score"] for p in posts) / total, 3)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total analysed", total)
    c2.metric("Positive", positive, f"{round(positive/total*100)}%")
    c3.metric("Negative", negative, f"{round(negative/total*100)}%")
    c4.metric("Neutral",  neutral,  f"{round(neutral/total*100)}%")
    c5.metric("Avg confidence", avg_score)

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)

    # ── Charts + Feed ─────────────────────────────────────────────────
    col_left, col_right = st.columns([1, 2])

    with col_left:
        st.markdown('<div class="section-header">Distribution</div>', unsafe_allow_html=True)

        # Bar chart
        chart_df = pd.DataFrame({
            "Sentiment": ["Positive", "Negative", "Neutral"],
            "Count": [positive, negative, neutral],
            "Color": ["#22c55e", "#ef4444", "#f59e0b"]
        })
        st.bar_chart(chart_df.set_index("Sentiment")["Count"])

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

        # Sentiment over time
        st.markdown('<div class="section-header">Trend (last 20 posts)</div>', unsafe_allow_html=True)
        recent = posts[:20]
        trend_df = pd.DataFrame({
            "Post": list(range(len(recent))),
            "Score": [
                p["score"] if p["label"] == "positive"
                else -p["score"] if p["label"] == "negative"
                else 0
                for p in recent
            ]
        })
        st.line_chart(trend_df.set_index("Post"))

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

        # Mood summary
        dominant = max(["positive", "negative", "neutral"], key=lambda x: sum(1 for p in posts if p["label"] == x))
        mood_color = "#22c55e" if dominant == "positive" else "#ef4444" if dominant == "negative" else "#f59e0b"
        mood_text = {
            "positive": "Overall mood is optimistic",
            "negative": "Overall mood is critical",
            "neutral": "Overall mood is balanced"
        }[dominant]

        st.markdown(f"""
        <div style='background:#0f0f1a; border:1px solid #1e1e2e; border-radius:12px; padding:20px; text-align:center'>
            <div style='font-size:11px; letter-spacing:2px; color:#4b4b6a; margin-bottom:8px'>COMMUNITY MOOD</div>
            <div style='font-size:22px; font-weight:800; color:{mood_color}'>{dominant.upper()}</div>
            <div style='font-size:12px; color:#6b6b8a; margin-top:4px'>{mood_text}</div>
        </div>
        """, unsafe_allow_html=True)

    with col_right:
        st.markdown('<div class="section-header">Live post feed</div>', unsafe_allow_html=True)

        # Filter buttons
        fc1, fc2, fc3, fc4 = st.columns(4)
        with fc1:
            show_all = st.button("ALL", use_container_width=True)
        with fc2:
            show_pos = st.button("POSITIVE", use_container_width=True)
        with fc3:
            show_neg = st.button("NEGATIVE", use_container_width=True)
        with fc4:
            show_neu = st.button("NEUTRAL", use_container_width=True)

        # Apply filter
        if show_pos:
            filtered = [p for p in posts if p["label"] == "positive"]
        elif show_neg:
            filtered = [p for p in posts if p["label"] == "negative"]
        elif show_neu:
            filtered = [p for p in posts if p["label"] == "neutral"]
        else:
            filtered = posts

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        # Render post cards
        for post in filtered[:20]:
            label = post["label"]
            score = post["score"]
            text  = post["text"]
            ptime = post.get("time", "")
            url   = post.get("url", "#")

            label_class = f"label-{label}"
            card_class  = label

            st.markdown(f"""
            <div class="post-card {card_class}">
                <span class="post-label {label_class}">{label}</span>
                <span class="post-score">{score}</span>
                <div class="post-text">{text[:140]}</div>
                <div class="post-meta">
                    <span>⏱ {ptime}</span>
                    <a href="{url}" target="_blank"
                       style="color:#3b3b5c; text-decoration:none">↗ open post</a>
                </div>
            </div>
            """, unsafe_allow_html=True)

# ── Auto refresh every 30 seconds ────────────────────────────────────
time.sleep(30)
st.rerun()