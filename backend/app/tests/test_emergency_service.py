from app.services.emergency_service import get_emergency_info


def test_india_emergency_numbers():
    info = get_emergency_info("India")

    assert info["police"] == "100"
    assert info["ambulance"] == "108"
    assert "112" in info["embassy_advice"]


def test_coimbatore_uses_india_emergency_numbers():
    info = get_emergency_info("Coimbatore, Tamil Nadu, India")

    assert info["police"] == "100"
    assert info["ambulance"] == "108"


def test_unknown_destination_keeps_generic_emergency_numbers():
    info = get_emergency_info("Unknown destination")

    assert info["police"] == "112"
    assert info["ambulance"] == "112"
