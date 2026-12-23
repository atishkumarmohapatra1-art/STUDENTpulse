
"""StudentPulse — Free Bluesky + Demo Streamlit Dashboard."""

import sys
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from streamlit_autorefresh import st_autorefresh
from sentiment import analyze
from modules.topics import detect_topic

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from modules.database import get_connection, save_post, fetch_posts, clear_posts
from modules.collector import fetch_recent_posts
from modules.analytics import rows_to_frame, sentiment_summary


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="StudentPulse",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}
.hero {
    padding: 1.3rem 1.5rem;
    border-radius: 16px;
    background: linear-gradient(110deg,#14213d,#315b91);
    color: white;
    margin-bottom: 1rem;
}
.hero h1 {
    color: white;
    margin: 0;
}
.hero p {
    color: #e6eefc;
    margin: .35rem 0 0;
}
.small-note {
    color: #64748b;
    font-size: .85rem;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <h1>📊 StudentPulse</h1>
    <p>AI-Powered Social Media Sentiment Analysis Dashboard</p>
</div>
""", unsafe_allow_html=True)

st.caption(
    "College project prototype • Public social posts • "
    "Aggregate sentiment insights only"
)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.header("⚙️ Controls")

    mode = st.radio(
        "Data source",
        ["Sample Dataset", "Live Bluesky API"]
    )

    st.divider()

    st.subheader("Collection Settings")

    query = st.text_input(
        "Search keywords",
        value="college"
    )

    limit = st.slider(
        "Maximum posts per fetch",
        min_value=10,
        max_value=100,
        value=50,
        step=10
    )

    # ----------------------------------------------
    # LIVE BLUESKY MODE
    # ----------------------------------------------

    if mode == "Live Bluesky API":

        st.success("Free public API — No token required")

        st.caption(
            "Fetch publicly available posts from Bluesky."
        )

        if st.button(
            "🔍 Fetch Latest Posts",
            type="primary",
            use_container_width=True
        ):

            if not query.strip():
                st.warning("Please enter a search keyword.")

            else:
                try:

                    with st.spinner(
                        "Fetching public posts from Bluesky..."
                    ):

                        incoming = fetch_recent_posts(
                            query=query,
                            limit=limit
                        )

                        conn = get_connection()

                        inserted = 0

                        for post in incoming:

                            inserted += int(
                                save_post(
                                    conn,
                                    post["post_id"],
                                    post.get("author_id"),
                                    post["text"],
                                    post["created_at"],
                                    post["score"],
                                    post["sentiment"],
                                    post["topic"],
                                    post["source"]
                                )
                            )

                        conn.close()

                    if incoming:
                        st.success(
                            f"Fetched {len(incoming)} posts. "
                            f"Saved {inserted} new posts."
                        )
                    else:
                        st.info(
                            "No matching public posts found."
                        )

                    st.rerun()

                except Exception as exc:

                    st.error(
                        f"Collection failed: {exc}"
                    )

    # ----------------------------------------------
    # SAMPLE DATA MODE
    # ----------------------------------------------

    else:

        st.info("Use sample data for offline demonstrations.")

        if st.button(
            "📂 Load Sample Data",
            type="primary",
            use_container_width=True
        ):

            import csv

            sample_path = ROOT / "sample_tweets.csv"

            if not sample_path.exists():

                st.error("sample_tweets.csv not found.")

            else:

                conn = get_connection()

                inserted = 0

                with sample_path.open(
                    newline="",
                    encoding="utf-8"
                ) as handle:

                    for row in csv.DictReader(handle):

                        score, label = analyze(row["text"])

                        inserted += int(
                            save_post(
                                conn,
                                row["id"],
                                row.get("username"),
                                row["text"],
                                row.get("created_at"),
                                score,
                                label,
                                detect_topic(row["text"]),
                                "Sample CSV"
                            )
                        )

                conn.close()

                st.success(
                    f"Sample data loaded. {inserted} new records added."
                )

                st.rerun()

    # ----------------------------------------------
    # DASHBOARD SETTINGS
    # ----------------------------------------------

    st.divider()

    auto_refresh = st.checkbox(
        "Auto-refresh dashboard (10 seconds)",
        value=False
    )

    if st.button(
        "🔄 Refresh Dashboard",
        use_container_width=True
    ):
        st.rerun()

    if st.button(
        "🗑️ Clear Database",
        use_container_width=True
    ):
        st.session_state["confirm_clear"] = True

    if st.session_state.get("confirm_clear"):

        st.warning(
            "This permanently deletes locally stored posts."
        )

        left, right = st.columns(2)

        if left.button("Confirm Delete"):

            conn = get_connection()
            clear_posts(conn)
            conn.close()

            st.session_state["confirm_clear"] = False

            st.rerun()

        if right.button("Cancel"):

            st.session_state["confirm_clear"] = False

            st.rerun()


# --------------------------------------------------
# AUTO REFRESH
# --------------------------------------------------

if auto_refresh:
    st_autorefresh(
        interval=10_000,
        key="studentpulse_auto_refresh"
    )


# --------------------------------------------------
# USER INPUT SENTIMENT ANALYSIS
# --------------------------------------------------

st.subheader("✍️ Analyze Your Sentiment")
st.write("Enter your own sentence to find its sentiment.")

user_text = st.text_area(
    "Enter your text",
    placeholder="Example: I am happy with my college placement.",
    key="user_sentiment_text",
)

if st.button("Analyze Sentiment", key="user_sentiment_button"):
    if user_text.strip():
        score, label = analyze(user_text)
        topic = detect_topic(user_text)

        st.markdown("### Analysis Result")
        st.write("**Sentiment:**", str(label).capitalize())
        st.write("**Sentiment Score:**", score)
        st.write("**Detected Topic:**", topic)

        normalized_label = str(label).lower()
        if normalized_label == "positive":
            st.success("Your text expresses a positive sentiment.")
        elif normalized_label == "negative":
            st.error("Your text expresses a negative sentiment.")
        else:
            st.info("Your text expresses a neutral sentiment.")
    else:
        st.warning("Please enter a sentence first.")


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

conn = get_connection()

rows = fetch_posts(
    conn,
    limit=10000
)

conn.close()

df = rows_to_frame(rows) if rows else pd.DataFrame()


if df.empty:

    st.info(
        "No posts available yet. "
        "Choose Sample Dataset and load sample data, "
        "or choose Live Bluesky API and fetch posts."
    )

    st.stop()


# --------------------------------------------------
# FILTERS
# --------------------------------------------------

st.subheader("🔎 Filter Posts")

colf1, colf2 = st.columns(2)

with colf1:

    topics = (
        ["All"]
        + sorted(df["topic"].dropna().unique().tolist())
    )

    selected_topic = st.selectbox(
        "Filter by Topic",
        topics
    )

with colf2:

    sentiments = [
        "All",
        "positive",
        "neutral",
        "negative"
    ]

    selected_sentiment = st.selectbox(
        "Filter by Sentiment",
        sentiments
    )


filtered = df.copy()

if selected_topic != "All":

    filtered = filtered[
        filtered["topic"] == selected_topic
    ]

if selected_sentiment != "All":

    filtered = filtered[
        filtered["sentiment"] == selected_sentiment
    ]


# --------------------------------------------------
# STATISTICS
# --------------------------------------------------

stats = sentiment_summary(filtered)

total = stats["total"]

positive_pct = (
    stats["positive"] / total * 100 if total else 0
)

neutral_pct = (
    stats["neutral"] / total * 100 if total else 0
)

negative_pct = (
    stats["negative"] / total * 100 if total else 0
)


# --------------------------------------------------
# KPI CARDS
# --------------------------------------------------

st.subheader("📈 Sentiment Statistics")

k1, k2, k3, k4 = st.columns(4)

k1.metric(
    "Posts Analysed",
    f"{total:,}"
)

k2.metric(
    "Positive",
    f"{stats['positive']:,}",
    f"{positive_pct:.1f}%"
)

k3.metric(
    "Neutral",
    f"{stats['neutral']:,}",
    f"{neutral_pct:.1f}%"
)

k4.metric(
    "Negative",
    f"{stats['negative']:,}",
    f"{negative_pct:.1f}%"
)


# --------------------------------------------------
# SENTIMENT OVERVIEW
# --------------------------------------------------

st.subheader("📊 Sentiment Overview")

chart1, chart2 = st.columns(2)

with chart1:

    sentiment_df = pd.DataFrame({
        "Sentiment": [
            "Positive",
            "Neutral",
            "Negative"
        ],
        "Posts": [
            stats["positive"],
            stats["neutral"],
            stats["negative"]
        ]
    })

    fig = px.pie(
        sentiment_df,
        names="Sentiment",
        values="Posts",
        hole=0.48,
        color="Sentiment",
        color_discrete_map={
            "Positive": "#16a34a",
            "Neutral": "#d97706",
            "Negative": "#dc2626"
        }
    )

    fig.update_layout(
        margin=dict(t=20, b=20, l=10, r=10),
        legend_title_text=""
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


with chart2:

    topic_df = (
        filtered.groupby(
            ["topic", "sentiment"]
        )
        .size()
        .reset_index(name="posts")
    )

    if not topic_df.empty:

        fig2 = px.bar(
            topic_df,
            x="topic",
            y="posts",
            color="sentiment",
            barmode="group",
            color_discrete_map={
                "positive": "#16a34a",
                "neutral": "#d97706",
                "negative": "#dc2626"
            },
            labels={
                "topic": "Topic",
                "posts": "Posts",
                "sentiment": "Sentiment"
            }
        )

        fig2.update_layout(
            margin=dict(t=20, b=20, l=10, r=10),
            xaxis_title=""
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

    else:

        st.info("No topic data available.")


# --------------------------------------------------
# SENTIMENT OVER TIME
# --------------------------------------------------

st.subheader("📅 Sentiment Over Time")

time_df = filtered.dropna(
    subset=["created_at"]
).copy()

if not time_df.empty:

    time_df["date"] = (
        time_df["created_at"]
        .dt.date
        .astype(str)
    )

    trend = (
        time_df.groupby(
            ["date", "sentiment"]
        )
        .size()
        .reset_index(name="posts")
    )

    fig3 = px.line(
        trend,
        x="date",
        y="posts",
        color="sentiment",
        markers=True,
        color_discrete_map={
            "positive": "#16a34a",
            "neutral": "#d97706",
            "negative": "#dc2626"
        }
    )

    fig3.update_layout(
        margin=dict(t=20, b=20, l=10, r=10),
        xaxis_title="Date",
        yaxis_title="Posts"
    )

    st.plotly_chart(
        fig3,
        use_container_width=True
    )

else:

    st.info("No valid timestamps available.")


# --------------------------------------------------
# RECENT POSTS
# --------------------------------------------------

st.subheader("📝 Recent Analysed Posts")

display_df = filtered[
    [
        "created_at",
        "topic",
        "sentiment",
        "score",
        "text",
        "source"
    ]
].copy()

display_df["created_at"] = (
    display_df["created_at"]
    .dt.strftime("%Y-%m-%d %H:%M UTC")
)

display_df = display_df.sort_values(
    "created_at",
    ascending=False
)

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# NEGATIVE SENTIMENT SIGNAL
# --------------------------------------------------

st.subheader("⚠️ Negative Sentiment Signal")

if negative_pct >= 40 and total >= 5:

    st.warning(
        f"Negative posts are {negative_pct:.1f}% "
        "of the filtered dataset. Review common topics "
        "and feedback. This is an aggregate indicator only."
    )

else:

    st.success(
        f"Negative posts are {negative_pct:.1f}% "
        "of the filtered dataset."
    )


# --------------------------------------------------
# CSV DOWNLOAD
# --------------------------------------------------

csv_bytes = display_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    "⬇️ Download Filtered Results (CSV)",
    csv_bytes,
    "studentpulse_results.csv",
    "text/csv"
)


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    f"Last dashboard load: "
    f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S UTC}"
)

st.caption(
    "StudentPulse | Free Bluesky Public API + Sample Dataset | "
    "AI Sentiment Analysis Project"
)
