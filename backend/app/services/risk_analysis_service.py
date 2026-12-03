"""Risk scoring and safety guidance for planned trips."""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any, Dict, Optional

from app.models.trip import Trip
from app.services.emergency_service import get_emergency_info
from app.services.weather_service import get_current_weather, get_forecast
from app.services.air_quality_service import get_air_quality

logger = logging.getLogger(__name__)

RISK_FACTORS_BY_DESTINATION = {
    "Afghanistan": 90,
    "Syria": 90,
    "Yemen": 85,
    "Iraq": 80,
    "Honduras": 70,
    "Mexico": 55,
    "United States": 40,
    "France": 20,
    "Japan": 15,
    "Canada": 20,
    "Australia": 20,
}

# Approximate city coordinates for common destinations
CITY_COORDINATES = {
    "london": (51.5074, -0.1278),
    "paris": (48.8566, 2.3522),
    "tokyo": (35.6762, 139.6503),
    "new york": (40.7128, -74.0060),
    "sydney": (33.8688, 151.2093),
    "toronto": (43.6532, -79.3832),
    "dubai": (25.2048, 55.2708),
    "bangkok": (13.7563, 100.5018),
    "mexico city": (19.4326, -99.1332),
    "istanbul": (41.0082, 28.9784),
    "moscow": (55.7558, 37.6173),
}


class RiskAnalysisService:
    """Compute traveler risk scores and safety recommendations."""

    async def analyze_trip_risk_async(
        self,
        trip: Trip,
        preferences: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Async version that includes weather and air quality data."""
        base_result = self.analyze_trip_risk(trip, preferences)
        
        # Get coordinates for destination
        lat, lon = self._get_destination_coordinates(trip.destination)
        weather_risk = 0
        weather_alerts = []
        weather_forecast_alerts = []
        air_quality_index = None
        air_quality_alerts = []
        
        # Fetch weather data if we have coordinates
        if lat and lon:
            try:
                weather_data = await get_current_weather(lat, lon)
                normalized_weather = weather_data.get("normalized", {})
                
                # Assess weather risk
                temp = normalized_weather.get("temp_c")
                wind_speed = normalized_weather.get("wind_speed_m_s")
                
                if temp is not None:
                    if temp < -10 or temp > 45:
                        weather_risk += 30
                        weather_alerts.append(f"Extreme temperature ({temp}°C) may pose health risks.")
                    elif temp < 0 or temp > 35:
                        weather_risk += 15
                        weather_alerts.append(f"Unusual temperature ({temp}°C) - plan accordingly.")
                
                if wind_speed is not None and wind_speed > 10:
                    weather_risk += 10
                    weather_alerts.append(f"High wind conditions ({wind_speed} m/s) expected.")
                    
            except Exception as e:
                logger.warning(f"Failed to fetch weather data: {e}")

            forecast_window_end = date.today() + timedelta(days=5)
            if trip.start_date <= forecast_window_end and trip.end_date >= date.today():
                try:
                    forecast_data = await get_forecast(lat, lon, days=5)
                    for forecast_day in forecast_data.get("normalized", []):
                        forecast_date = date.fromisoformat(forecast_day["date"])
                        precipitation = forecast_day.get("precipitation_mm")
                        if (
                            trip.start_date <= forecast_date <= trip.end_date
                            and isinstance(precipitation, (int, float))
                            and precipitation >= 10
                        ):
                            weather_forecast_alerts.append(
                                f"Heavy rain forecast for {forecast_date.isoformat()} "
                                f"(about {precipitation:.0f} mm). Consider moving outdoor activities indoors."
                            )
                    weather_risk += min(5 * len(weather_forecast_alerts), 15)
                except Exception as e:
                    logger.warning("Failed to fetch trip-date weather forecast: %s", e)
        
        # Fetch air quality data if we have coordinates
        if lat and lon:
            try:
                aq_data = await get_air_quality(lat, lon)
                normalized_aq = aq_data.get("normalized", {})
                
                aqi = normalized_aq.get("aqi")
                pm25 = normalized_aq.get("pm25")
                
                if aqi is not None:
                    air_quality_index = aqi
                    # AQI scale: 1-50 (good), 51-100 (moderate), 101-150 (unhealthy for sensitive), 151-200 (unhealthy), 201+ (very unhealthy)
                    if aqi > 200:
                        weather_risk += 25
                        air_quality_alerts.append(f"Very unhealthy air quality (AQI {aqi}) - use respiratory protection.")
                    elif aqi > 150:
                        weather_risk += 15
                        air_quality_alerts.append(f"Unhealthy air quality (AQI {aqi}) - limit outdoor activity.")
                    elif aqi > 100:
                        weather_risk += 10
                        air_quality_alerts.append(f"Unhealthy air quality for sensitive groups (AQI {aqi}).")
                
                if pm25 is not None and pm25 > 35:
                    weather_risk += 5
                    air_quality_alerts.append(f"High PM2.5 levels ({pm25} μg/m³) - respiratory caution advised.")
                    
            except Exception as e:
                logger.warning(f"Failed to fetch air quality data: {e}")
        
        # Cap weather risk contribution
        weather_risk = min(weather_risk, 30)
        
        # Update base result with weather and air quality factors
        base_result["weather_risk_score"] = weather_risk
        base_result["air_quality_index"] = air_quality_index
        base_result["weather_alerts"] = weather_alerts
        base_result["weather_forecast_alerts"] = weather_forecast_alerts
        base_result["air_quality_alerts"] = air_quality_alerts
        
        # Adjust overall risk score with weather factors
        adjusted_risk = base_result["risk_score"] + weather_risk
        adjusted_risk = max(0, min(100, adjusted_risk))
        base_result["risk_score"] = adjusted_risk
        base_result["risk_level"] = self._risk_level(adjusted_risk)
        base_result["safety_meter"] = max(0, 100 - adjusted_risk)
        
        # Update summary with weather/air quality info
        if weather_alerts or weather_forecast_alerts or air_quality_alerts:
            base_result["summary"] = (
                f"This trip has a {base_result['risk_level'].lower()} risk profile (score: {adjusted_risk}). "
                f"Weather and air quality factors may require additional preparation."
            )
        if weather_forecast_alerts:
            base_result["suggested_actions"].insert(
                0,
                "Keep indoor alternatives ready for outdoor activities on rainy forecast dates.",
            )
        
        return base_result

    def analyze_trip_risk(
        self,
        trip: Trip,
        preferences: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        total_days = self._calculate_total_days(trip.start_date, trip.end_date)
        budget_per_day = max(1, trip.budget // total_days)
        destination = trip.destination or "Unknown destination"
        risk_score = 20
        risk_factors: list[str] = []

        country = destination.split(",")[-1].strip() if "," in destination else destination
        country_risk = self._destination_risk_score(country)
        risk_score += country_risk
        if country_risk:
            risk_factors.append(f"Destination risk profile suggests caution for {country}.")

        if total_days > 10:
            risk_score += 10
            risk_factors.append("Longer trips increase exposure to local risks and require stronger planning.")

        if any(interest in ["adventure", "outdoors", "hiking"] for interest in trip.interests):
            risk_score += 10
            risk_factors.append("Adventure-focused activities can increase safety exposure.")

        if trip.travelers == 1:
            risk_score += 5
            risk_factors.append("Solo travel requires extra attention to local logistics and health resources.")

        if preferences:
            if preferences.get("travel_style") == "budget":
                risk_score += 5
                risk_factors.append("Budget travel choices can reduce comfort and safety margins.")
            if preferences.get("preferred_pace") == "packed":
                risk_score += 5
                risk_factors.append("A packed itinerary may leave less time for rest and local adjustments.")

        if budget_per_day < 100:
            risk_score += 10
            risk_factors.append("Lower daily budget suggests more reliance on economy transport and lodging.")
        elif budget_per_day > 300:
            risk_score -= 5

        risk_score = max(0, min(100, risk_score))
        risk_level = self._risk_level(risk_score)
        safety_meter = max(0, 100 - risk_score)

        actions = self._build_suggested_actions(risk_score, country)
        emergency_contacts = get_emergency_info(country)
        summary = (
            f"This trip has a {risk_level.lower()} risk profile with a score of {risk_score}. "
            f"Plan rest days and local safety checks to keep your journey comfortable."
        )

        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "summary": summary,
            "safety_meter": safety_meter,
            "risk_factors": risk_factors or ["Maintain situational awareness and verify local guidance."],
            "suggested_actions": actions,
            "emergency_contacts": emergency_contacts,
            "weather_risk_score": 0,
            "air_quality_index": None,
            "weather_alerts": [],
            "weather_forecast_alerts": [],
            "air_quality_alerts": [],
        }

    def _get_destination_coordinates(self, destination: str) -> tuple[float | None, float | None]:
        """Extract or estimate coordinates for a destination."""
        if not destination:
            return None, None
        
        dest_lower = destination.lower()
        
        # Check known cities
        for city, (lat, lon) in CITY_COORDINATES.items():
            if city in dest_lower:
                return lat, lon
        
        # Try to use first city name
        city = destination.split(",")[0].strip().lower()
        if city in CITY_COORDINATES:
            return CITY_COORDINATES[city]
        
        return None, None

    def _calculate_total_days(self, start_date: Any, end_date: Any) -> int:
        if start_date is None or end_date is None:
            return 1
        try:
            return max(1, (end_date - start_date).days + 1)
        except Exception:
            return 1

    def _destination_risk_score(self, destination: str) -> int:
        for key, score in RISK_FACTORS_BY_DESTINATION.items():
            if key.lower() in destination.lower():
                return score
        return 10

    def _risk_level(self, score: int) -> str:
        if score <= 30:
            return "Low"
        if score <= 60:
            return "Moderate"
        return "High"

    def _build_suggested_actions(self, risk_score: int, country: str) -> list[str]:
        actions = [
            "Share your itinerary with a trusted contact before you depart.",
            "Keep local emergency numbers and embassy contacts easy to access.",
            "Avoid unfamiliar areas after dark and choose well-reviewed accommodations.",
        ]
        if risk_score >= 70:
            actions.append(f"Consult updated travel advisories and health alerts for {country} before departure.")
        elif risk_score >= 40:
            actions.append("Keep a digital copy of your documents and confirm local transport options in advance.")
        else:
            actions.append("Stay flexible and monitor local weather or public transit updates during the trip.")
        return actions
