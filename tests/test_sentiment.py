from sentiment import analyze
from modules.topics import detect_topic

def test_positive_text():
    score, label = analyze("I love this amazing college fest!")
    assert score > 0
    assert label == "positive"

def test_negative_text():
    score, label = analyze("The exam was terrible and stressful.")
    assert score < 0
    assert label == "negative"

def test_neutral_text():
    score, label = analyze("The Python lab starts at 10 AM tomorrow.")
    assert label == "neutral"

def test_topic_detection():
    assert detect_topic("My placement interview is tomorrow") == "Placements"
