
"""StudentPulse — Free Bluesky + Demo CLI Utility.

Commands:
    python bot.py demo
    python bot.py collect --query college --limit 50
    python bot.py report
    python bot.py check "I loved the coding workshop"
"""

import argparse
import csv
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

from sentiment import analyze
from modules.topics import detect_topic
from modules.database import (
    get_connection,
    save_post,
    fetch_posts
)
from modules.collector import fetch_recent_posts

SAMPLE_FILE = ROOT / "sample_tweets.csv"


# --------------------------------------------------
# LOAD DEMO DATA
# --------------------------------------------------

def load_demo():

    if not SAMPLE_FILE.exists():
        print("Error: sample_tweets.csv not found.")
        return

    inserted = 0

    conn = get_connection()

    try:

        with SAMPLE_FILE.open(
            newline="",
            encoding="utf-8"
        ) as handle:

            for row in csv.DictReader(handle):

                text = row["text"]

                score, label = analyze(text)

                inserted += int(
                    save_post(
                        conn,
                        row["id"],
                        row.get("username"),
                        text,
                        row.get("created_at"),
                        score,
                        label,
                        detect_topic(text),
                        "Sample CSV"
                    )
                )

    finally:
        conn.close()

    print("\nSTUDENTPULSE — DEMO DATA")
    print("-----------------------")
    print("Source: Sample CSV")
    print(f"New records inserted: {inserted}")
    print("Demo data loaded successfully!")


# --------------------------------------------------
# COLLECT FREE BLUESKY POSTS
# --------------------------------------------------

def collect(query, limit):

    if not query.strip():
        print("Error: Search keyword cannot be empty.")
        return

    if limit < 1 or limit > 100:
        print("Error: Limit must be between 1 and 100.")
        return

    print("\nConnecting to Bluesky Public API...")
    print(f"Search keyword: {query}")
    print(f"Maximum posts: {limit}")

    try:

        posts = fetch_recent_posts(
            query=query,
            limit=limit
        )

        if not posts:
            print("\nNo matching public posts found.")
            return

        conn = get_connection()

        inserted = 0

        try:

            for post in posts:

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

        finally:
            conn.close()

        print("\nCOLLECTION SUCCESSFUL")
        print("---------------------")
        print(f"Posts fetched: {len(posts)}")
        print(f"New records saved: {inserted}")
        print("Source: Bluesky Public API")

    except Exception as exc:

        print("\nCOLLECTION FAILED")
        print("-----------------")
        print(f"Reason: {exc}")


# --------------------------------------------------
# GENERATE SENTIMENT REPORT
# --------------------------------------------------

def report():

    conn = get_connection()

    try:
        rows = fetch_posts(conn)
    finally:
        conn.close()

    if not rows:
        print("No posts found.")
        print("Run: python bot.py demo")
        return

    total = len(rows)

    print("\n================================")
    print("      STUDENTPULSE REPORT")
    print("================================")

    print(f"Total posts analysed: {total}")

    for label in (
        "positive",
        "neutral",
        "negative"
    ):

        count = sum(
            1 for row in rows
            if row["sentiment"] == label
        )

        percentage = count / total * 100

        print(
            f"{label.title():<10}: "
            f"{count:>4} ({percentage:.1f}%)"
        )

    print("\nLATEST ANALYSED POSTS")
    print("---------------------")

    for row in rows[:5]:

        print(
            f"\n[{row['sentiment'].upper()}] "
            f"[{row['topic']}]"
        )

        print(row["text"][:150])

    print("\n================================")


# --------------------------------------------------
# ANALYSE ONE TEXT
# --------------------------------------------------

def check_text(text):

    score, label = analyze(text)

    topic = detect_topic(text)

    print("\nSTUDENTPULSE SENTIMENT RESULT")
    print("-----------------------------")

    print(f"Text      : {text}")
    print(f"Sentiment : {label.upper()}")
    print(f"Score     : {score:+.4f}")
    print(f"Topic     : {topic}")

    print("-----------------------------")


# --------------------------------------------------
# MAIN CLI
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description=(
            "StudentPulse AI Sentiment Analysis "
            "using free Bluesky public posts"
        )
    )

    sub = parser.add_subparsers(
        dest="command",
        required=True
    )

    # Demo command
    sub.add_parser(
        "demo",
        help="Load sample dataset"
    )

    # Live Bluesky collection
    collect_parser = sub.add_parser(
        "collect",
        help="Fetch public Bluesky posts"
    )

    collect_parser.add_argument(
        "--query",
        required=True,
        help="Keyword to search"
    )

    collect_parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximum number of posts (1-100)"
    )

    # Report command
    sub.add_parser(
        "report",
        help="Display sentiment report"
    )

    # Single text analysis
    check_parser = sub.add_parser(
        "check",
        help="Analyse one text"
    )

    check_parser.add_argument(
        "text",
        help="Text to analyse"
    )

    args = parser.parse_args()

    if args.command == "demo":

        load_demo()

    elif args.command == "collect":

        collect(
            args.query,
            args.limit
        )

    elif args.command == "report":

        report()

    elif args.command == "check":

        check_text(args.text)


if __name__ == "__main__":
    main()
