# Student Sentiment Twitter Bot

A simple Python bot that collects student tweets, analyses their sentiment
(positive / neutral / negative), stores results in SQLite and can post a
summary tweet.

The core uses **only the Python standard library**. `tweepy` is needed only
for live Twitter/X access.

## Files
| File | Purpose |
|------|---------|
| `sentiment.py` | Rule-based sentiment analyzer (lexicon, negation, intensifiers, emojis) |
| `bot.py` | Collector, SQLite storage, report and summary-tweet poster |
| `sample_tweets.csv` | Sample data so the project runs without any API key |

## Quick start (no API needed)
```
python bot.py demo
python bot.py report
python bot.py post
python bot.py check "I failed my exam, so stressed"
```

## Live Twitter/X mode
```
pip install tweepy
export X_BEARER_TOKEN="..."          # Windows: set X_BEARER_TOKEN=...
python bot.py collect --query "#examstress OR #college" --limit 50
```
To post the summary tweet also set `X_API_KEY`, `X_API_SECRET`,
`X_ACCESS_TOKEN`, `X_ACCESS_SECRET`, then run `python bot.py post --send`.
Check the current X API access tier, as free access to search is limited.

## How it works
1. **Collect:** tweets come from the X API (or the sample CSV).
2. **Clean:** URLs, mentions and hashtag symbols are removed and stretched
   letters are collapsed ("soooo" becomes "soo").
3. **Score:** each word has a strength from -3 to +3. Negations ("not happy")
   flip it, intensifiers ("very") boost it, and emojis and "!" are counted.
   The total is normalised to a score between -1 and +1.
4. **Label:** score >= 0.05 is positive, <= -0.05 is negative, otherwise neutral.
5. **Store and report:** results go into `sentiments.db`, and the report shows
   counts, percentages and common words.

## Ethics and privacy
- Only public tweets are analysed and results are shown in aggregate.
- Usernames are stored as one-way hashes, not in plain text.
- Follow X's developer terms and never commit API keys to Git.

## Ideas to extend
- Swap the analyzer for VADER or a Hugging Face model and compare accuracy.
- Hand-label 200 tweets and compute accuracy, precision, recall and F1.
- Add a Streamlit dashboard for sentiment over time.
