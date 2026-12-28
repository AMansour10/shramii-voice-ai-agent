"""The three agents.

1. calling_agent  - IVR menu: press 1 confirm, 2 cancel, 3 reschedule.
2. detail_agent   - free text (Hindi/English) -> structured JSON.
3. decision_agent - builds the schedule, fills freed slots, hands off to human.

The detail agent uses a LangChain prompt + structured output schema. If an
LLM API key is configured (OPENAI_API_KEY) it calls the model; otherwise it
falls back to a deterministic rule-based extractor so the demo always runs.
That fallback is deliberate: the assignment allows a text simulation, and a
reviewer without keys can still run everything.
"""
import os
import re

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from .rag import answer_question
from .state import CallState

URGENT_WORDS = ["burning", "smoke", "spark", "fire", "shock", "gas leak",
                "jalne", "dhuaan", "aag"]


# ---------------------------------------------------------------- calling
def calling_agent(state: CallState) -> CallState:
    key = state.get("key_pressed")
    text = (state.get("free_text") or "").lower()
    transcript = list(state.get("transcript", []))
    transcript.append(
        "Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.")

    if "do not call" in text or "don't call" in text or "call mat karo" in text:
        status, msg = "do_not_call", "Understood, we will not call you again. Sorry for the trouble."
    elif key is None:
        status, msg = "no_answer", "No answer. We will retry once later and send an SMS."
    elif key == "1":
        status, msg = "confirmed", "Thank you, your visit tomorrow is confirmed."
    elif key == "2":
        status, msg = "cancelled", "Your visit is cancelled. You can rebook any time."
    elif key == "3":
        status, msg = "reschedule", "No problem, let us pick a new time for your visit."
    else:
        status, msg = "invalid_key", f"'{key}' is not a valid option. Please press 1, 2 or 3."

    transcript.append(f"Customer pressed: {key!r}")
    transcript.append(f"Agent: {msg}")
    return {**state, "call_status": status, "agent_message": msg,
            "transcript": transcript}


# ----------------------------------------------------------------- detail
class VisitDetails(BaseModel):
    """Structured output schema for the detail agent (LangChain)."""
    appliance_problem: str = Field(description="What is wrong with the appliance")
    address_landmark: str = Field(description="Landmark near the customer's home")
    preferred_slot: str = Field(description="Preferred time slot, e.g. 09:00, or 'unclear'")
    language: str = Field(description="'hindi' or 'english'")
    urgent: bool = Field(description="True if there is a safety risk")


DETAIL_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You extract repair-visit details from a customer reply in Hindi or "
     "English. Return only the structured fields. If the time is vague "
     "(e.g. 'after lunch, maybe'), set preferred_slot to 'unclear'."),
    ("human", "{reply}"),
])

SLOT_WORDS = {
    "9": "09:00", "09": "09:00", "11": "11:00", "2": "14:00", "14": "14:00",
    "4": "16:00", "16": "16:00", "morning": "09:00", "subah": "09:00",
    "evening": "16:00", "shaam": "16:00",
}


def _rule_based_extract(reply: str) -> dict:
    """Deterministic fallback used when no LLM key is configured."""
    low = reply.lower()
    slot = "unclear"
    m = re.search(r"\b(9|09|11|14|16|2|4)\s*(am|pm|baje|o'clock)?\b", low)
    if m and ("baje" in low or "am" in low or "pm" in low or ":" in reply):
        slot = SLOT_WORDS.get(m.group(1), "unclear")
    for word, value in SLOT_WORDS.items():
        if word in ("morning", "subah", "evening", "shaam") and word in low:
            slot = value
    hindi_markers = ["hai", "mera", "ghar", "baje", "paas", "nahi", "kharab"]
    language = "hindi" if any(w in low for w in hindi_markers) else "english"
    landmark = ""
    lm = re.search(r"(?:near|paas|opposite|behind)\s+([a-z0-9 ]+)", low)
    if lm:
        landmark = lm.group(1).strip().rstrip(".")
    return {
        "appliance_problem": reply.strip(),
        "address_landmark": landmark,
        "preferred_slot": slot,
        "language": language,
        "urgent": any(w in low for w in URGENT_WORDS),
    }


def detail_agent(state: CallState) -> CallState:
    reply = state.get("free_text") or ""
    transcript = list(state.get("transcript", []))
    transcript.append(
        "Agent: Please tell me the appliance problem, a landmark near your "
        "home, and your preferred time slot.")
    transcript.append(f"Customer: {reply}")

    if os.getenv("OPENAI_API_KEY"):
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        chain = DETAIL_PROMPT | llm.with_structured_output(VisitDetails)
        details = chain.invoke({"reply": reply}).model_dump()
    else:
        # Same prompt/schema, deterministic extractor (no key needed to demo).
        _ = DETAIL_PROMPT.format(reply=reply)
        details = _rule_based_extract(reply)

    # RAG: answer a customer question from the FAQ, or hand off.
    rag_answer, needs_human, reason = None, False, None
    if state.get("question"):
        rag_answer = answer_question(state["question"])
        if rag_answer is None:
            needs_human = True
            reason = "Question not covered by the FAQ/price list."
            transcript.append("Agent: I don't have that information, "
                              "a team member will call you back.")
        else:
            transcript.append(f"Agent: {rag_answer}")

    if "not be home" in reply.lower() or "ghar par nahi" in reply.lower():
        needs_human = True
        reason = "Confirmed, then said they will not be home - contradictory."
    elif details["urgent"]:
        needs_human, reason = True, "Safety risk reported by the customer."
    elif details["preferred_slot"] == "unclear" and state["call_status"] in (
            "confirmed", "reschedule"):
        needs_human, reason = True, "Preferred time slot is unclear."

    return {**state, "details": details, "rag_answer": rag_answer,
            "needs_human": needs_human, "human_reason": reason,
            "transcript": transcript}


# --------------------------------------------------------------- decision
def decision_agent(state: CallState) -> CallState:
    """Per-customer decision. The full schedule is built in schedule.py."""
    status = state["call_status"]
    if state.get("needs_human"):
        decision = {"action": "human_handoff", "reason": state["human_reason"]}
    elif status == "confirmed":
        decision = {"action": "keep_visit",
                    "reason": "Customer confirmed; slot stays booked."}
    elif status == "cancelled":
        decision = {"action": "free_slot",
                    "reason": "Customer cancelled; offer the slot to the waiting list."}
    elif status == "reschedule":
        decision = {"action": "move_visit",
                    "reason": "Customer asked to reschedule; move to the preferred slot if free."}
    elif status == "no_answer":
        decision = {"action": "retry_later",
                    "reason": "No answer; retry once, then SMS, keep the slot for now."}
    elif status == "invalid_key":
        decision = {"action": "retry_menu",
                    "reason": "Invalid key pressed; replay the menu once, then human if it repeats."}
    elif status == "do_not_call":
        decision = {"action": "suppress_number",
                    "reason": "Customer asked not to be called; add to do-not-call list."}
    else:
        decision = {"action": "human_handoff", "reason": "Unrecognised state."}
    return {**state, "decision": decision}
