
"""Free Bluesky public post collector."""

import requests

from sentiment import analyze
from modules.topics import detect_topic

BLUESKY_URL = (
    "https://api.bsky.app/xrpc/app.bsky.feed.searchPosts"
)


def fetch_recent_posts(query, limit=50):

    query = (query or "").strip()

    if not query:
        raise ValueError("Please enter a search keyword.")

    limit = max(1, min(int(limit), 100))

    try:
        response = requests.get(
            BLUESKY_URL,
            params={
                "q": query,
                "limit": limit,
                "sort": "latest"
            },
            timeout=25
        )

        response.raise_for_status()

        data = response.json()

    except requests.exceptions.HTTPError as exc:

        status = exc.response.status_code

        if status == 403:
            raise RuntimeError(
                "Bluesky API access forbidden (403). "
                "Try another network or retry later."
            )

        if status == 429:
            raise RuntimeError(
                "Rate limit reached. Please wait and retry."
            )

        raise RuntimeError(
            f"Bluesky API error: {status}"
        )

    except requests.exceptions.RequestException as exc:

        raise RuntimeError(
            f"Network connection failed: {exc}"
        )

    results = []

    for post in data.get("posts", []):

        record = post.get("record", {})
        author = post.get("author", {})

        text = record.get("text", "").strip()

        if not text:
            continue

        score, sentiment = analyze(text)

        post_uri = post.get("uri")

        if not post_uri:
            continue

        results.append({
            "post_id": post_uri,
            "author_id": author.get("did", "unknown"),
            "text": text,
            "created_at": record.get("createdAt"),
            "score": score,
            "sentiment": sentiment,
            "topic": detect_topic(text),
            "source": "Bluesky"
        })

    return results
