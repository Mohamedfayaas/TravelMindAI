"""Simple finance helpers for trip cost splitting."""
from typing import List, Dict


def split_trip_cost(trip, travelers: int | None = None) -> Dict:
    """Compute an even split of the trip.budget across travelers.

    Returns a dict: { per_person, total, breakdown: [{participant, amount}, ...] }
    If `travelers` is not provided, uses `trip.travelers`.
    """
    total = int(trip.budget or 0)
    count = int(travelers) if travelers else int(getattr(trip, "travelers", 1) or 1)
    if count <= 0:
        count = 1

    base = total // count
    remainder = total - (base * count)

    breakdown: List[Dict] = []
    for i in range(count):
        amt = base + (1 if i < remainder else 0)
        breakdown.append({"participant": f"person_{i+1}", "amount": amt})

    return {"per_person": base + (1 if remainder > 0 else 0), "total": total, "breakdown": breakdown}
