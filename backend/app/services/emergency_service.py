from typing import Dict

# Minimal emergency info dataset for a few sample destinations.
# In production, replace with a curated dataset or external data source.
_EMERGENCY_INFO = {
    "India": {
        "police": "100",
        "ambulance": "108",
        "embassy_advice": "For nationwide emergency response, dial 112.",
    },
    "France": {
        "police": "+33 17 00 00 00",
        "ambulance": "+33 15 00 00 00",
        "embassy_advice": "Register with local embassy via https://france.example.gov",
    },
    "Japan": {
        "police": "+81 3-1234-5678",
        "ambulance": "+81 3-8765-4321",
        "embassy_advice": "Locate nearest embassy via https://japan.example.gov",
    },
}

_INDIA_DESTINATIONS = (
    "coimbatore",
    "kovai",
    "tamil nadu",
)


def get_emergency_info(country_or_destination: str) -> Dict:
    # Attempt straightforward country match first
    key = country_or_destination.strip()
    info = next(
        (value for country, value in _EMERGENCY_INFO.items() if country.lower() == key.lower()),
        None,
    )
    if info:
        return info

    if any(destination in key.lower() for destination in _INDIA_DESTINATIONS):
        return _EMERGENCY_INFO["India"]

    # Try naive mapping by prefix
    for k in _EMERGENCY_INFO.keys():
        if k.lower() in key.lower():
            return _EMERGENCY_INFO[k]

    # Fallback generic emergency numbers
    return {
        "police": "112",
        "ambulance": "112",
        "embassy_advice": "Contact nearest embassy or consult local authorities",
    }
