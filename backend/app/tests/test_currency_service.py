import pytest
import asyncio

from app.services import currency_service


@pytest.mark.asyncio
async def test_get_rate_and_convert(monkeypatch):
    async def fake_fetch(url, params=None):
        assert params == {"from": "USD", "to": "EUR"}
        return {"rates": {params["to"]: 1.5}}

    monkeypatch.setattr(currency_service, "_fetch", fake_fetch)

    rate = await currency_service.get_rate("USD", "EUR")
    assert rate == 1.5

    converted = await currency_service.convert(10, "USD", "EUR")
    assert converted == 15.0


@pytest.mark.asyncio
async def test_rate_request_uses_frankfurter_compatible_endpoint(monkeypatch):
    async def fake_fetch(url, params=None):
        assert url == "https://api.frankfurter.dev/v1/latest"
        assert params == {"from": "USD", "to": "INR"}
        return {"rates": {"INR": 92.97}}

    monkeypatch.setattr(currency_service, "_fetch", fake_fetch)

    assert await currency_service.get_rate("usd", "inr") == 92.97
