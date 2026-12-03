import pytest

from app.services.maps_service import _canonicalize_geocode_address


@pytest.mark.parametrize(
    "address",
    ["Tuticorn Tamilnadu", "Tuticorin, Tamil Nadu", "Thoothukudi"],
)
def test_tuticorin_spellings_resolve_to_thoothukudi(address: str) -> None:
    assert _canonicalize_geocode_address(address) == "Thoothukudi, Tamil Nadu, India"


def test_canonicalize_geocode_address_preserves_other_destinations() -> None:
    assert _canonicalize_geocode_address("Chennai, Tamil Nadu") == "Chennai, Tamil Nadu"
