from datetime import date
from types import SimpleNamespace

from app.core.currencies import currency_code_for_destination
from app.services.budget_optimizer_service import BudgetOptimizerService


def test_currency_lookup_uses_destination_country():
    assert currency_code_for_destination("Nagercoil, Tamil Nadu, India") == "INR"
    assert currency_code_for_destination("Paris, France") == "EUR"
    assert currency_code_for_destination("Tokyo, Japan") == "JPY"
    assert currency_code_for_destination("Bali, Indonesia") == "IDR"
    assert currency_code_for_destination("Unknown place") == "INR"


def test_budget_estimate_uses_local_currency_for_destination():
    trip = SimpleNamespace(
        id=1,
        destination="Paris, France",
        travelers=2,
        budget=2000,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
    )

    analysis = BudgetOptimizerService().analyze_trip_budget(trip)

    assert analysis["currency_code"] == "EUR"
    assert "€" in analysis["summary"]
    assert analysis["daily_spending_prediction"][0]["accommodation_cost"] < 1000
