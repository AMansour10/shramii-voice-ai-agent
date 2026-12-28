"""Shared state that flows through the LangGraph.

Every agent reads from and writes to this one dictionary. That is the whole
idea of LangGraph state: no agent calls another directly, they communicate
through the state, and the graph decides who runs next.
"""
from typing import TypedDict, Optional


class CallState(TypedDict, total=False):
    customer: dict            # mock customer + booked visit
    key_pressed: Optional[str]  # what the customer pressed (None = no answer)
    free_text: Optional[str]    # what the customer said/typed afterwards
    question: Optional[str]     # a question the customer asked (for RAG)
    call_status: str          # confirmed / cancelled / reschedule / no_answer / invalid_key / do_not_call
    agent_message: str        # what the calling agent says back
    details: dict             # structured JSON from the detail agent
    rag_answer: Optional[str]  # answer from the FAQ, or None if not found
    decision: dict            # decision agent output for this customer
    needs_human: bool
    human_reason: Optional[str]
    transcript: list          # every turn, saved to MongoDB
