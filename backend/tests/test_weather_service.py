import pytest

import asyncio


@pytest.mark.asyncio
async def test_get_current_weather_openweathermap(monkeypatch):
    """When provider is openweathermap, service returns raw+normalized with expected keys."""
    import app.services.weather_service as ws

    # Prepare fake openweathermap JSON
    fake_resp = {
        "main": {"temp": 10.5, "feels_like": 9.8, "humidity": 80},
        "weather": [{"description": "light rain"}],
        "wind": {"speed": 3.2},
        "sys": {"sunrise": 1000, "sunset": 2000},
    }

    class DummyResponse:
        def __init__(self, data):
            self._data = data

        def raise_for_status(self):
            return None

        def json(self):
            return self._data

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url, params=None):
            return DummyResponse(fake_resp)

    monkeypatch.setattr(ws, "settings", ws.settings)
    monkeypatch.setattr(ws.settings, "WEATHER_PROVIDER", "openweathermap")
    monkeypatch.setattr(ws.settings, "WEATHER_API_KEY", "fake-key")
    monkeypatch.setattr("httpx.AsyncClient", DummyClient)

    out = await ws.get_current_weather(51.5, -0.12)
    assert isinstance(out, dict)
    assert "raw" in out and "normalized" in out
    assert out["normalized"].get("temp_c") == 10.5
    assert out["normalized"].get("description") == "light rain"


@pytest.mark.asyncio
async def test_get_current_weather_open_meteo(monkeypatch):
    """When provider is open-meteo, service returns normalized fields based on current_weather."""
    import app.services.weather_service as ws

    fake_resp = {"current_weather": {"temperature": 22.1, "windspeed": 5.0, "weathercode": 3}}

    class DummyResponse:
        def __init__(self, data):
            self._data = data

        def raise_for_status(self):
            return None

        def json(self):
            return self._data

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url, params=None):
            return DummyResponse(fake_resp)

    monkeypatch.setattr(ws, "settings", ws.settings)
    monkeypatch.setattr(ws.settings, "WEATHER_PROVIDER", "open-meteo")
    monkeypatch.setattr(ws.settings, "WEATHER_API_KEY", None)
    monkeypatch.setattr("httpx.AsyncClient", DummyClient)

    out = await ws.get_current_weather(51.5, -0.12)
    assert isinstance(out, dict)
    assert "raw" in out and "normalized" in out
    assert out["normalized"].get("temp_c") == 22.1
    assert out["normalized"].get("wind_speed_m_s") == 5.0
