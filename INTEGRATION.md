# Integration design (one page, no code)

How the Voice AI Agent plugs into an existing booking platform.

```mermaid
flowchart LR
    BP[Booking platform] -->|GET /visits?date=tomorrow| ORCH[Agent orchestrator<br/>LangGraph]
    ORCH -->|place call| TEL[Telephony<br/>Twilio / Exotel]
    TEL -->|webhook: key pressed, speech| ORCH
    ORCH -->|PATCH /visits/id status| BP
    ORCH -->|POST /schedule| BP
    ORCH --> PG[(PostgreSQL)]
    ORCH --> MG[(MongoDB)]
    ORCH -->|urgent / unclear| HQ[Human queue<br/>CRM ticket + callback]
```

## APIs (platform → agent, agent → platform)

| Direction | Endpoint | Purpose |
|---|---|---|
| Platform → Agent | `GET /api/visits?date=tomorrow&status=booked` | Pull tomorrow's visits to confirm |
| Platform → Agent | `GET /api/waiting-list` | Customers waiting for a freed slot |
| Agent → Platform | `PATCH /api/visits/{id}` `{status: confirmed/cancelled/rescheduled}` | Write back each call outcome |
| Agent → Platform | `POST /api/schedule` | Publish the final technician schedule |
| Agent → Platform | `POST /api/tickets` | Create a human callback ticket (urgent/unclear/RAG miss) |
| Agent → Platform | `POST /api/customers/{id}/do-not-call` | Suppress a number permanently |

## Webhooks (telephony → agent)

- `POST /webhooks/call/answered` — call picked up; agent plays the IVR menu.
- `POST /webhooks/call/dtmf` — key pressed (1/2/3/other) → calling agent.
- `POST /webhooks/call/speech` — transcribed free text → detail agent.
- `POST /webhooks/call/status` — no-answer / busy / failed → retry policy.
- All webhooks are idempotent (keyed by `call_id`) and signature-verified.

## Database tables

PostgreSQL: `technicians`, `customers` (with `do_not_call`), `visits`,
`waiting_list`, `call_responses`, `final_schedule` with
`UNIQUE(technician_id, slot)` to make double booking impossible.
MongoDB: `call_logs` documents (transcript, extracted JSON, decision log).

## Failure handling

- **No answer / busy:** retry once after 30 min, then SMS with a confirm
  link; slot is held until the retry window closes.
- **Invalid key twice:** end the call politely, create a human callback.
- **Speech not understood / vague time:** never guess — human handoff with
  the transcript attached.
- **LLM or RAG failure:** fall back to the deterministic extractor and the
  FAQ; if still unsure, human handoff. The customer never hears an error.
- **Telephony outage:** calls are queued with exponential backoff; visits
  not reached by the cutoff are flagged in the platform for manual calling.
- **Race on a slot:** the database unique constraint rejects the second
  booking; the agent re-runs the decision step for that customer.
- **Do-not-call:** checked before every outbound call; suppression is
  immediate and permanent.
