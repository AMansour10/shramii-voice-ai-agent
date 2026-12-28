# Voice AI Agent — Shramii AI/ML Intern Assignment

**Abdelrahman Mansour**

A small multi-agent system that calls customers to confirm tomorrow's
appliance-repair visits, collects details, and builds the technicians'
schedule. Mock data only: 10 visits, 3 technicians, 4 waiting-list customers.
Text simulation (allowed by the brief); telephony can be plugged in later.

## Run it (2 minutes, no keys needed)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

This runs all 8 required test cases plus 2 extra visits, prints each
decision with a one-line reason, builds tomorrow's schedule, and writes
`output/test_case_results.json`, `output/postgres_export.json` and
`output/mongo_export.json`.

Optional extras (`.env`, see `.env.example`):

- `OPENAI_API_KEY` — detail agent uses a real LLM with LangChain structured
  output instead of the deterministic fallback extractor.
- `LANGSMITH_TRACING=true` + `LANGSMITH_API_KEY` — every LangGraph run is
  traced in LangSmith automatically. Share one successful trace (a confirmed
  visit) and one failed trace (e.g. the urgent burning-smell case, which
  ends in human handoff) from smith.langchain.com.
- `DATABASE_URL` / `MONGO_URL` — write to real PostgreSQL/MongoDB.
  `docker compose up -d` starts both.

## Architecture

```mermaid
flowchart TD
    A[Calling agent<br/>press 1 confirm / 2 cancel / 3 reschedule] -->|confirmed or reschedule| B[Detail agent<br/>free text Hindi/English to JSON + RAG]
    A -->|cancel / no answer / invalid key / do-not-call| C[Decision agent]
    B --> C
    C -->|urgent, unclear, RAG miss, full slot| D[Human handoff]
    C -->|otherwise| E[Schedule builder<br/>fill freed slots from waiting list]
    E --> F[(PostgreSQL<br/>visits, schedule)]
    B --> G[(MongoDB<br/>transcripts, JSON, logs)]
```

- **LangGraph** (`app/graph.py`) — the three agents are nodes sharing one
  state dict (`app/state.py`). Conditional edges route confirmed/reschedule
  calls to the detail agent, everything else straight to the decision agent,
  and unsafe/unclear cases to a human-handoff node.
- **LangChain** (`app/agents.py`) — the detail agent is a
  `ChatPromptTemplate` + Pydantic structured-output schema
  (`VisitDetails`). With an API key it calls the model; without one it uses
  a deterministic extractor behind the same schema so the demo always runs.
- **RAG** (`app/rag.py`) — TF-IDF retrieval over a self-written FAQ/price
  list. Below the similarity threshold it returns nothing and the agent
  hands off to a human instead of guessing (test case 7).
- **Decision/schedule** (`app/schedule.py`) — confirmed visits stay,
  cancelled slots are filled from the waiting list in order, reschedules
  move only into a free slot, and every choice gets a one-line reason.
  Occupied `(technician, slot)` pairs are tracked in a set, and the
  PostgreSQL schema adds `UNIQUE(technician_id, slot)`, so the same slot
  can never be booked twice.

## Why two databases?

| Database | Stores | Why there |
|---|---|---|
| PostgreSQL | customers, visits, technicians, waiting list, call responses, final schedule | Relational data with constraints; uniqueness of a technician slot must be enforced by the database, and schedule queries are joins. |
| MongoDB | call transcripts, extracted JSON, agent decision logs | Shape varies per call (turns, languages, fields present); documents fit naturally and are easy to query by decision, e.g. `{"decision.action": "human_handoff"}`. |

Demo queries are in `app/db.py`: one SQL query listing tomorrow's schedule
by technician, one Mongo query finding human-handoff cases.

## The 8 test cases

| # | Customer behaviour | System response |
|---|---|---|
| 1 | Presses 7 | Invalid key message, menu replayed once, then human if repeated |
| 2 | Does not answer | Retry once later + SMS, slot kept for now |
| 3 | Presses 1, then "I will not be home" | Contradiction detected → human handoff |
| 4 | "Come sometime after lunch, maybe" | Slot unclear → human handoff |
| 5 | Asks for a slot that is already full | No double booking → human handoff with reason |
| 6 | Reports a burning smell | Urgent/safety → immediate human handoff |
| 7 | "How much will the repair cost?" (not in FAQ) | RAG miss → says so, passes to human |
| 8 | "Do not call me again" | Number suppressed, slot freed to waiting list |

Full machine-readable results: `output/test_case_results.json`.
Fine-tuning samples: `data_finetuning_samples.jsonl` (10 examples,
Hindi + English → the same JSON schema).
Integration design: `INTEGRATION.md`.
