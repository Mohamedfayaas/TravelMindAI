from datetime import date, datetime, timedelta
from typing import List, Dict


# Simple stubbed events provider. In future this can call Eventbrite or other APIs.
_SAMPLE_EVENTS = {
    "Paris": [
        {"id": "paris-1", "title": "Open-air Jazz Night", "date": "2026-08-03", "venue": "Le Jardin"},
        {"id": "paris-2", "title": "Street Food Market", "date": "2026-08-04", "venue": "Marché du Food"},
    ],
    "Tokyo": [
        {"id": "tokyo-1", "title": "Cherry Blossom Festival (preview)", "date": "2026-03-28", "venue": "Ueno Park"},
    ],
}


def get_local_events(destination: str, start_date: date, end_date: date) -> List[Dict]:
    """Return a short list of local events for the destination.

    Currently returns static sample data; intended to be replaced by an API call.
    """
    # Normalize lookup key
    key = destination.split(",")[0].strip()
    events = _SAMPLE_EVENTS.get(key, [])

    # Filter by date range if possible
    results = []
    for ev in events:
        try:
            ev_date = datetime.fromisoformat(ev["date"]).date()
        except Exception:
            continue
        if start_date <= ev_date <= end_date:
            results.append(ev)

    # If none, return an empty list (caller may show suggestions)
    return results
