"""RAG over a short FAQ + price list that we wrote ourselves.

Retrieval: TF-IDF cosine similarity (scikit-learn). If the best match is
below the threshold, we return None and the agent hands off to a human
instead of guessing - that is the behaviour the assignment asks for.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

FAQ = [
    ("What are your visiting hours?",
     "Our technicians visit between 9 AM and 6 PM, Monday to Saturday."),
    ("How much is the visiting charge?",
     "The visiting charge is Rs 299, adjusted against the repair bill."),
    ("What is the price of a washing machine service?",
     "A washing machine general service costs Rs 499 plus parts."),
    ("Do you give a warranty on repairs?",
     "Yes, every repair carries a 90-day service warranty."),
    ("What is the duration of a service appointment?",
     "Most visits finish within 45 to 60 minutes."),
    ("Which payment methods do you accept?",
     "We accept UPI, cards and cash after the repair is done."),
    ("Can I reschedule my visit?",
     "Yes, you can reschedule free of charge up to 2 hours before the visit."),
    ("Do you bring spare parts with you?",
     "Technicians carry common spare parts; rare parts may need a second visit."),
]

_questions = [q for q, _ in FAQ]
_vectorizer = TfidfVectorizer(stop_words="english")
_matrix = _vectorizer.fit_transform(_questions)
THRESHOLD = 0.45


def answer_question(question: str):
    """Return the FAQ answer, or None when the FAQ does not cover it."""
    vec = _vectorizer.transform([question])
    scores = cosine_similarity(vec, _matrix)[0]
    best = scores.argmax()
    if scores[best] < THRESHOLD:
        return None
    return FAQ[best][1]
