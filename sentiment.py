"""Sentiment analysis utilities powered by VADER."""
import re
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_MENTION_RE = re.compile(r"@\w+")
_SPACE_RE = re.compile(r"\s+")

def clean_text(text: str) -> str:
    """Remove URLs and mentions while preserving useful words and emojis."""
    text = _URL_RE.sub(" ", str(text or ""))
    text = _MENTION_RE.sub(" ", text)
    return _SPACE_RE.sub(" ", text).strip()

def analyze(text: str):
    """Return (compound_score, label); compound score ranges from -1 to +1."""
    cleaned = clean_text(text)
    score = _analyzer.polarity_scores(cleaned)["compound"]
    if score >= 0.05:
        label = "positive"
    elif score <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return round(float(score), 4), label
