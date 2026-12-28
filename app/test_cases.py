"""The 8 required test cases, mapped onto the 10 mock visits.

Visits V09/V10 are plain confirms so the schedule has kept visits too.
"""
from .mock_data import VISITS

CASES = [
    # (case no, visit index, key pressed, free text, question)
    (1, 0, "7", None, None),                                   # presses 7
    (2, 1, None, None, None),                                  # no answer
    (3, 2, "1", "Actually, I will not be home tomorrow", None),
    (4, 3, "3", "Come sometime after lunch, maybe", None),     # vague time
    (5, 4, "3", "I want the 2 pm slot only, near City Mall", None),  # full slot
    (6, 5, "1", "There is a burning smell from the washing machine, near the park", None),
    (7, 6, "1", "Fridge is not cooling, near the metro station, 2 pm slot",
     "How much will the repair cost?"),                        # RAG miss
    (8, 7, None, "Do not call me again", None),                # do not call
    (0, 8, "1", "Geyser water is not heating, near Green Park, 9 am", None),
    (0, 9, "2", None, None),                                   # plain cancel
]


def build_inputs():
    inputs = []
    for case_no, idx, key, text, question in CASES:
        inputs.append({
            "case_no": case_no,
            "customer": VISITS[idx],
            "key_pressed": key,
            "free_text": text,
            "question": question,
            "transcript": [],
        })
    return inputs
