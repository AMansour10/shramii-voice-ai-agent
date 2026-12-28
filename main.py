"""Run the whole simulation: 10 calls -> decisions -> tomorrow's schedule.

LangSmith: set LANGSMITH_TRACING=true and LANGSMITH_API_KEY in .env and
every graph run is traced automatically (LangGraph does this natively).
Share one successful and one failed trace from smith.langchain.com.
"""
import json
import os
from pathlib import Path

from app.db import save_results
from app.graph import build_graph
from app.mock_data import TECHNICIANS
from app.schedule import build_schedule
from app.test_cases import build_inputs

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def main():
    graph = build_graph()
    results = []
    for case in build_inputs():
        case_no = case.pop("case_no")
        result = graph.invoke(case)
        result["case_no"] = case_no
        results.append(result)
        label = f"Case {case_no}" if case_no else "Extra "
        print(f"\n[{label}] {result['customer']['customer']} "
              f"({result['customer']['visit_id']})")
        print(f"  status   : {result['call_status']}")
        if result.get("details"):
            print(f"  details  : {json.dumps(result['details'])}")
        print(f"  decision : {result['decision']['action']} - "
              f"{result['decision']['reason']}")

    outcome = build_schedule(results)
    print("\n=== Tomorrow's schedule ===")
    names = {t["id"]: t["name"] for t in TECHNICIANS}
    for tech_id, entries in outcome["schedule"].items():
        print(f"{names[tech_id]} ({tech_id}):")
        for e in entries:
            print(f"  {e['slot']}  {e['customer']} - {e['appliance']} [{e['source']}]")
    print("\n=== Human cases ===")
    for h in outcome["human_cases"]:
        print(f"  {h['customer']}: {h['reason']}")
    print("\n=== Why (one line each) ===")
    for line in outcome["reasons"]:
        print(f"  {line}")

    save_results(results, outcome)
    out = Path("output")
    out.mkdir(exist_ok=True)
    (out / "test_case_results.json").write_text(json.dumps(
        [{"case_no": r["case_no"], "customer": r["customer"]["customer"],
          "call_status": r["call_status"], "details": r.get("details", {}),
          "decision": r["decision"]} for r in results], indent=2))
    print("\nSaved: output/test_case_results.json, output/postgres_export.json, "
          "output/mongo_export.json")
    if os.getenv("LANGSMITH_TRACING") == "true":
        print("LangSmith tracing is ON - traces at smith.langchain.com")


if __name__ == "__main__":
    main()
