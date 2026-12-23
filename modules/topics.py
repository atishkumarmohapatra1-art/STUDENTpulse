"""Simple, explainable topic tagging for student-related posts."""
TOPIC_KEYWORDS = {
    "Exams": ["exam", "examination", "test", "result", "syllabus", "study", "backlog", "marks"],
    "Placements": ["placement", "job", "interview", "internship", "salary", "recruitment", "career"],
    "Campus Life": ["campus", "college", "hostel", "canteen", "library", "fest", "class"],
    "Teaching & Learning": ["teacher", "professor", "lecture", "lab", "assignment", "course", "lesson"],
    "Facilities": ["wifi", "transport", "food", "washroom", "infrastructure", "classroom", "facility"],
}

def detect_topic(text: str) -> str:
    lowered = str(text or "").lower()
    for topic, words in TOPIC_KEYWORDS.items():
        if any(word in lowered for word in words):
            return topic
    return "Other"
