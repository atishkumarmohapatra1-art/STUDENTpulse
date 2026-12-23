"""Analytics helpers for dashboard charts and summaries."""
import pandas as pd

def rows_to_frame(rows):
    records = [dict(row) for row in rows]
    if not records:
        return pd.DataFrame(columns=["post_id", "text", "created_at", "score", "sentiment", "topic", "source"])
    frame = pd.DataFrame(records)
    frame["created_at"] = pd.to_datetime(frame["created_at"], errors="coerce", utc=True)
    return frame

def sentiment_summary(frame):
    if frame.empty:
        return {"total": 0, "positive": 0, "neutral": 0, "negative": 0}
    counts = frame["sentiment"].value_counts().to_dict()
    total = len(frame)
    return {
        "total": total,
        "positive": counts.get("positive", 0),
        "neutral": counts.get("neutral", 0),
        "negative": counts.get("negative", 0),
    }
