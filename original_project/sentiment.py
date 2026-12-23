"""
sentiment.py - A small, dependency-free, rule-based sentiment analyzer
tuned for student tweets (exams, assignments, placements, campus life).

Usage:
    from sentiment import analyze
    score, label = analyze("Finally passed my exam!! so happy")
"""
import math
import re

# ---- Lexicon: word -> strength (-3 .. +3) ---------------------------------
LEXICON = {
    # positive
    "good": 1.5, "great": 2.5, "awesome": 3, "amazing": 3, "excellent": 3,
    "happy": 2.5, "love": 3, "loved": 3, "like": 1, "nice": 1.5, "best": 2.5,
    "fun": 2, "enjoy": 2, "enjoyed": 2, "excited": 2.5, "proud": 2.5,
    "passed": 2.5, "pass": 1.5, "topper": 2, "won": 2.5, "win": 2,
    "cleared": 2, "selected": 2, "placed": 2.5, "placement": 1,
    "scholarship": 2, "thanks": 1.5, "thank": 1.5, "helpful": 2,
    "easy": 1.5, "relaxed": 2, "relaxing": 2, "calm": 1.5, "confident": 2,
    "motivated": 2.5, "inspired": 2.5, "interesting": 1.5, "learned": 1.5,
    "learning": 1, "improved": 2, "success": 2.5, "successful": 2.5,
    "perfect": 3, "wonderful": 3, "brilliant": 3, "grateful": 2.5,
    "celebrate": 2.5, "celebrating": 2.5, "holiday": 1.5, "vacation": 1.5,
    "finished": 1, "done": 1, "relief": 2, "relieved": 2, "yay": 2.5,
    "well": 1, "better": 1.5, "blessed": 2.5, "cool": 1.5, "super": 2,
    # negative
    "bad": -2, "terrible": -3, "awful": -3, "horrible": -3, "worst": -3,
    "hate": -3, "hated": -3, "sad": -2.5, "angry": -2.5, "upset": -2,
    "stressed": -2.5, "stress": -2, "stressful": -2.5, "anxious": -2.5,
    "anxiety": -2.5, "depressed": -3, "depressing": -3, "tired": -1.5,
    "exhausted": -2.5, "overwhelmed": -2.5, "burnout": -3, "burnt": -2,
    "fail": -2.5, "failed": -3, "failing": -2.5, "backlog": -2.5,
    "boring": -2, "bored": -1.5, "difficult": -1.5, "hard": -1,
    "tough": -1.5, "worried": -2, "worry": -1.5, "scared": -2.5,
    "afraid": -2, "nervous": -1.5, "panic": -2.5, "panicking": -2.5,
    "cry": -2, "crying": -2.5, "cried": -2, "lonely": -2.5, "alone": -1.5,
    "hopeless": -3, "pressure": -2, "sleepless": -2, "unfair": -2.5,
    "useless": -2.5, "waste": -2, "wasted": -2, "rejected": -2.5,
    "reject": -2, "lost": -1.5, "miss": -1, "missed": -1.5, "pain": -2,
    "sick": -2, "ill": -2, "headache": -1.5, "confused": -1.5,
    "confusing": -1.5, "late": -1, "deadline": -0.5, "cramming": -1.5,
    "ugh": -2, "sucks": -2.5, "suck": -2, "annoying": -2, "annoyed": -2,
    "frustrated": -2.5, "frustrating": -2.5, "disappointed": -2.5,
    "disappointing": -2.5, "struggling": -2.5, "struggle": -2,
    "worse": -2, "mess": -2, "nightmare": -3, "dreading": -2.5,
}

# emojis / emoticons
EMOJIS = {
    "😊": 2, "😀": 2, "😃": 2, "😄": 2, "😁": 2, "😍": 3, "❤": 2.5, "👍": 2,
    "🎉": 2.5, "🥳": 2.5, "😎": 1.5, "🙌": 2, "✨": 1, "💪": 1.5, "😂": 1,
    ":)": 1.5, ":D": 2, "<3": 2.5,
    "😢": -2.5, "😭": -2.5, "😡": -3, "😞": -2.5, "😩": -2.5, "😫": -2.5,
    "😔": -2, "😰": -2.5, "😱": -2, "👎": -2, "💔": -2.5, "🥲": -1,
    ":(": -1.5, ":'(": -2.5,
}

NEGATIONS = {
    "not", "no", "never", "none", "nobody", "nothing", "neither", "nor",
    "cannot", "without", "hardly", "barely",
}
INTENSIFIERS = {
    "very": 1.3, "really": 1.3, "so": 1.3, "extremely": 1.5, "totally": 1.3,
    "absolutely": 1.5, "too": 1.2, "super": 1.3, "damn": 1.3, "quite": 1.1,
    "slightly": 0.7, "kinda": 0.8, "bit": 0.8,
}

URL_RE = re.compile(r"https?://\S+|www\.\S+")
MENTION_RE = re.compile(r"@\w+")
TOKEN_RE = re.compile(r"[a-z']+")
REPEAT_RE = re.compile(r"(.)\1{2,}")


def clean(text: str) -> str:
    """Remove URLs, mentions, '#' signs and collapse repeated letters."""
    text = URL_RE.sub(" ", text)
    text = MENTION_RE.sub(" ", text)
    text = text.replace("#", " ")
    text = REPEAT_RE.sub(r"\1\1", text)      # soooo -> soo, goood -> good
    return text.lower()


def _is_negation(tok: str) -> bool:
    return tok in NEGATIONS or tok.endswith("n't")


def analyze(text: str):
    """Return (score, label). score is in [-1, 1]; label is
    'positive', 'negative' or 'neutral'."""
    raw = text
    text = clean(text)
    tokens = TOKEN_RE.findall(text)

    total = 0.0
    for i, tok in enumerate(tokens):
        val = LEXICON.get(tok)
        if val is None and tok.endswith("s") and tok[:-1] in LEXICON:
            val = LEXICON[tok[:-1]]
        if val is None:
            continue
        # intensifier directly before the word
        if i > 0 and tokens[i - 1] in INTENSIFIERS:
            val *= INTENSIFIERS[tokens[i - 1]]
        # negation within the previous 3 words flips and softens the word
        if any(_is_negation(t) for t in tokens[max(0, i - 3):i]):
            val *= -0.74
        total += val

    for sym, val in EMOJIS.items():
        total += val * raw.count(sym)

    # exclamation marks amplify whatever the sentiment already is
    if total != 0:
        total += math.copysign(0.3 * min(raw.count("!"), 3), total)

    score = total / math.sqrt(total * total + 15)   # normalise to (-1, 1)
    if score >= 0.05:
        label = "positive"
    elif score <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return round(score, 3), label


if __name__ == "__main__":
    for t in [
        "Finally passed my exam!! so happy 🎉",
        "I'm not happy with this syllabus, so stressed",
        "Class at 9am tomorrow.",
    ]:
        print(analyze(t), "<-", t)
