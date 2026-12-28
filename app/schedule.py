"""Decision agent, part 2: build tomorrow's technician schedule.

Rules:
- Confirmed visits stay where they are.
- A cancelled visit frees its (technician, slot); the first waiting-list
  customer who fits takes it. A slot can never be booked twice because we
  track occupied (technician, slot) pairs in a set and check before adding.
- Reschedules move only if the preferred slot is free for some technician;
  otherwise the case goes to a human with a one-line reason.
- Urgent / unclear / do-not-call cases never enter the schedule silently.
"""
from .mock_data import TECHNICIANS, WAITING_LIST


def build_schedule(results: list[dict]) -> dict:
    occupied = set()          # (technician_id, slot) already booked
    schedule = {t["id"]: [] for t in TECHNICIANS}
    freed, human_cases, reasons = [], [], []

    # Reserve slots of human-handoff cases first: their visit is unresolved,
    # so nobody else may take that (technician, slot) meanwhile.
    for r in results:
        if r["decision"]["action"] == "human_handoff":
            occupied.add((r["customer"]["technician"], r["customer"]["slot"]))

    # Pass 1: keep confirmed visits, collect freed slots.
    for r in results:
        visit, action = r["customer"], r["decision"]["action"]
        key = (visit["technician"], visit["slot"])
        if action == "keep_visit":
            assert key not in occupied, f"double booking: {key}"
            occupied.add(key)
            schedule[visit["technician"]].append(
                {"slot": visit["slot"], "customer": visit["customer"],
                 "appliance": visit["appliance"], "source": "confirmed"})
            reasons.append(f"{visit['customer']}: kept - confirmed on the call.")
        elif action == "free_slot":
            freed.append(key)
            reasons.append(f"{visit['customer']}: cancelled - slot freed.")
        elif action == "human_handoff":
            human_cases.append({"customer": visit["customer"],
                                "reason": r["decision"]["reason"]})
            reasons.append(f"{visit['customer']}: human - {r['decision']['reason']}")
        elif action == "move_visit":
            preferred = r.get("details", {}).get("preferred_slot", "unclear")
            placed = False
            for tech in TECHNICIANS:
                k = (tech["id"], preferred)
                if preferred in tech["slots"] and k not in occupied:
                    occupied.add(k)
                    schedule[tech["id"]].append(
                        {"slot": preferred, "customer": visit["customer"],
                         "appliance": visit["appliance"], "source": "rescheduled"})
                    reasons.append(
                        f"{visit['customer']}: moved to {preferred} with {tech['name']}.")
                    placed = True
                    break
            if not placed:
                human_cases.append(
                    {"customer": visit["customer"],
                     "reason": f"Preferred slot {preferred} is already full."})
                reasons.append(
                    f"{visit['customer']}: human - preferred slot {preferred} is full.")
            freed.append(key)  # original slot is released either way
        else:  # retry_later / retry_menu / suppress_number
            reasons.append(f"{visit['customer']}: {action} - {r['decision']['reason']}")
            if action == "suppress_number":
                freed.append(key)

    # Pass 2: fill freed slots from the waiting list, in order.
    waiting = list(WAITING_LIST)
    for tech_id, slot in freed:
        if not waiting:
            reasons.append(f"{tech_id} {slot}: stays empty - waiting list exhausted.")
            continue
        if (tech_id, slot) in occupied:
            continue
        customer = waiting.pop(0)
        occupied.add((tech_id, slot))
        schedule[tech_id].append(
            {"slot": slot, "customer": customer["customer"],
             "appliance": customer["appliance"], "source": "waiting_list"})
        reasons.append(
            f"{customer['customer']}: promoted from waiting list into {tech_id} {slot}.")

    for entries in schedule.values():
        entries.sort(key=lambda e: e["slot"])
    return {"schedule": schedule, "human_cases": human_cases,
            "reasons": reasons, "still_waiting": waiting}
