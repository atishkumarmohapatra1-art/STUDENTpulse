"""Optional continuous X filtered-stream worker.

Run separately from the dashboard:
    python stream_worker.py --query '"college" OR "exam" OR "placement"'

Requires X API filtered-stream access. Recent-search polling remains available
from the dashboard if the account does not have streaming access.
"""
import argparse
import os
from pathlib import Path
from dotenv import load_dotenv
import tweepy

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

from sentiment import analyze
from modules.topics import detect_topic
from modules.database import get_connection, save_post

class StudentPulseStream(tweepy.StreamingClient):
    def on_tweet(self, tweet):
        score, label = analyze(tweet.text)
        conn = get_connection()
        save_post(
            conn,
            tweet.id,
            getattr(tweet, "author_id", None),
            tweet.text,
            getattr(tweet, "created_at", None),
            score,
            label,
            detect_topic(tweet.text),
            "X filtered stream",
        )
        conn.close()
        print(f"[{label.upper()}] {tweet.text[:140]}")
        return True

    def on_errors(self, errors):
        print("X stream reported an error:", errors)
        return True

    def on_exception(self, exception):
        print("X stream exception:", exception)
        return super().on_exception(exception)

def main():
    parser = argparse.ArgumentParser(description="StudentPulse live X stream worker")
    parser.add_argument("--query", default='"college" OR "exam" OR "placement"',
                        help="Keyword expression for the X filtered stream")
    parser.add_argument("--reset-rules", action="store_true",
                        help="Delete existing rules before adding the StudentPulse rule")
    args = parser.parse_args()

    token = os.getenv("X_BEARER_TOKEN")
    if not token:
        raise SystemExit("Set X_BEARER_TOKEN in your .env file.")
    stream = StudentPulseStream(token, wait_on_rate_limit=True)

    if args.reset_rules:
        existing = stream.get_rules()
        if existing.data:
            stream.delete_rules([rule.id for rule in existing.data])

    stream.add_rules(tweepy.StreamRule(f"({args.query}) -is:retweet lang:en",
                                       tag="StudentPulse student topics"))
    print("StudentPulse stream is running. Press Ctrl+C to stop.")
    stream.filter(tweet_fields=["created_at", "author_id", "lang"])

if __name__ == "__main__":
    main()
