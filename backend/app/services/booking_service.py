from urllib.parse import urlencode
from datetime import date


def build_flight_search_url(
    destination: str,
    start_date: date,
    end_date: date,
    travelers: int = 1,
    origin: str = "",
) -> str:
    """Return a Google Flights search with trip details in its search query."""
    route = f"from {origin} to {destination}" if origin else f"to {destination}"
    query = (
        f"Flights {route} on {start_date.isoformat()} returning "
        f"{end_date.isoformat()} for {travelers} travelers"
    )
    return "https://www.google.com/travel/flights?" + urlencode({"q": query})


def build_train_search_url() -> str:
    """Return the official IRCTC train search page."""
    return "https://www.irctc.co.in/nget/train-search"


def build_bus_search_url() -> str:
    """Return the redBus live search page."""
    return "https://www.redbus.in/"


def build_booking_url(destination: str, checkin: date, checkout: date, guests: int = 1) -> str:
    params = {
        "ss": destination,
        "checkin_monthday": checkin.day,
        "checkin_month": checkin.month,
        "checkin_year": checkin.year,
        "checkout_monthday": checkout.day,
        "checkout_month": checkout.month,
        "checkout_year": checkout.year,
        "group_adults": guests,
    }
    return "https://www.booking.com/searchresults.html" + "?" + urlencode(params)


def build_klook_search_url(search_term: str) -> str:
    """Return a Klook experience search URL for a destination or attraction."""
    return "https://www.klook.com/search/?" + urlencode({"query": search_term})
