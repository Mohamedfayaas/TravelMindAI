import pytest
import asyncio

from app.services import currency_service


@pytest.mark.asyncio
async def test_get_rate_and_convert(monkeypatch):
    async def fake_fetch(url, params=None):
        return {"rates": {params["symbols"]: 1.5}}

    monkeypatch.setattr(currency_service, "_fetch", fake_fetch)

    rate = await currency_service.get_rate("USD", "EUR")
    assert rate == 1.5

    converted = await currency_service.convert(10, "USD", "EUR")
    assert converted == 15.0
