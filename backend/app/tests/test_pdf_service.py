from datetime import date, datetime, timezone

from app.models.trip import TripStatus
from app.schemas.trip import TripDetailOut
from app.services import pdf_service


def test_reportlab_fallback_generates_a_valid_itinerary_pdf(monkeypatch):
    monkeypatch.setattr(pdf_service, "WEASYPRINT_AVAILABLE", False)
    trip = TripDetailOut(
        id=1,
        user_id=1,
        destination="Rameswaram",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 3),
        budget=12000,
        interests=["culture"],
        travelers=2,
        status=TripStatus.completed,
        created_at=datetime.now(timezone.utc),
        itinerary_days=[
            {
                "id": 1,
                "trip_id": 1,
                "day_number": 1,
                "title": "Temple and coast",
                "activities": [
                    {
                        "id": "ramanathaswamy",
                        "time": "09:00",
                        "title": "Ramanathaswamy Temple",
                        "description": "Visit the historic temple and its corridors.",
                        "type": "sightseeing",
                        "cost": 0,
                        "duration": "2 hours",
                        "location": {
                            "lat": 9.2881,
                            "lng": 79.3129,
                            "name": "Rameswaram",
                        },
                    }
                ],
                "estimated_cost": 1500,
                "meal_suggestions": {
                    "breakfast": "Local breakfast",
                    "lunch": "Vegetarian thali",
                    "dinner": "Seafood",
                },
            }
        ],
    )

    content = pdf_service.PDFService().generate_itinerary_pdf(trip)

    assert content.startswith(b"%PDF-")
    assert b"%%EOF" in content[-64:]
