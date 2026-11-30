from datetime import date
from typing import List, Dict


def get_local_events(destination: str, start_date: date, end_date: date) -> List[Dict]:
    """Return no scheduled events until a live event provider is configured."""
    return []
