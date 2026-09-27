from urllib.parse import urlencode
from datetime import date


def build_skyscanner_url(destination: str, start_date: date, end_date: date, travelers: int = 1) -> str:
    """Return a Skyscanner search URL prefilled for the destination and dates.

    This is a best-effort URL builder; no API key needed.
    """
    # Skyscanner supports query parameters for origin/destination search pages.
    params = {
        "adults": travelers,
        "departure_date": start_date.isoformat(),
        "return_date": end_date.isoformat(),
        "destination": destination,
    }
    return "https://www.skyscanner.com/transport/flights/" + "?" + urlencode(params)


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
