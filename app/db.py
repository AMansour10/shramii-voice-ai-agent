"""Database layer.

PostgreSQL  -> structured, relational data: customers, visits, technicians,
               waiting list, call responses, final schedule. The schedule
               table has UNIQUE(technician_id, slot) so the same slot can
               never be booked twice, even if two agents race.
MongoDB     -> flexible documents: call transcripts, extracted JSON,
               agent decision logs. Their shape changes per call, so a
               document store fits better than fixed columns.

Both are optional for the demo: if DATABASE_URL / MONGO_URL are not set,
the same data is written to local JSON files so a reviewer can run
everything with zero setup. docker-compose.yml starts real databases.
"""
import json
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "output"
OUT.mkdir(exist_ok=True)

POSTGRES_SCHEMA = """
CREATE TABLE IF NOT EXISTS technicians (
    id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY, name TEXT NOT NULL, phone TEXT UNIQUE NOT NULL,
    do_not_call BOOLEAN DEFAULT FALSE);
CREATE TABLE IF NOT EXISTS visits (
    visit_id TEXT PRIMARY KEY, customer_phone TEXT REFERENCES customers(phone),
    appliance TEXT, slot TEXT, technician_id TEXT REFERENCES technicians(id),
    status TEXT);
CREATE TABLE IF NOT EXISTS waiting_list (
    id SERIAL PRIMARY KEY, customer_name TEXT, phone TEXT, appliance TEXT,
    position INT);
CREATE TABLE IF NOT EXISTS call_responses (
    id SERIAL PRIMARY KEY, visit_id TEXT REFERENCES visits(visit_id),
    key_pressed TEXT, status TEXT, created_at TIMESTAMPTZ DEFAULT now());
CREATE TABLE IF NOT EXISTS final_schedule (
    technician_id TEXT REFERENCES technicians(id), slot TEXT NOT NULL,
    customer_name TEXT, appliance TEXT, source TEXT,
    UNIQUE (technician_id, slot));          -- no double booking, ever
"""

SCHEDULE_QUERY = """
SELECT t.name AS technician, s.slot, s.customer_name, s.appliance, s.source
FROM final_schedule s JOIN technicians t ON t.id = s.technician_id
ORDER BY t.name, s.slot;
"""

HUMAN_CASES_QUERY = {  # MongoDB: find cases sent to a human
    "decision.action": "human_handoff"
}


def save_results(results: list[dict], schedule: dict) -> None:
    if os.getenv("DATABASE_URL"):
        _save_postgres(results, schedule)
    else:
        (OUT / "postgres_export.json").write_text(json.dumps(
            {"schema": POSTGRES_SCHEMA, "schedule_query": SCHEDULE_QUERY,
             "final_schedule": schedule["schedule"]}, indent=2))

    if os.getenv("MONGO_URL"):
        _save_mongo(results)
    else:
        docs = [_mongo_document(r) for r in results]
        (OUT / "mongo_export.json").write_text(json.dumps(
            {"documents": docs,
             "human_cases_query": HUMAN_CASES_QUERY,
             "human_cases_found": [d for d in docs
                                   if d["decision"]["action"] == "human_handoff"]},
            indent=2))


def _mongo_document(r: dict) -> dict:
    return {
        "visit_id": r["customer"]["visit_id"],
        "customer": r["customer"]["customer"],
        "call_status": r["call_status"],
        "transcript": r.get("transcript", []),
        "extracted_details": r.get("details", {}),
        "decision": r["decision"],
    }


def _save_postgres(results, schedule):
    import psycopg  # pip install "psycopg[binary]"
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute(POSTGRES_SCHEMA)
        for tech_id, entries in schedule["schedule"].items():
            for e in entries:
                conn.execute(
                    "INSERT INTO final_schedule VALUES (%s,%s,%s,%s,%s) "
                    "ON CONFLICT (technician_id, slot) DO NOTHING",
                    (tech_id, e["slot"], e["customer"], e["appliance"], e["source"]))


def _save_mongo(results):
    from pymongo import MongoClient  # pip install pymongo
    client = MongoClient(os.environ["MONGO_URL"])
    collection = client["shramii"]["call_logs"]
    collection.insert_many([_mongo_document(r) for r in results])
    print("Human cases:", list(collection.find(HUMAN_CASES_QUERY)))
