from dataclasses import dataclass
from random import uniform

import requests

from app.config import OPENWEATHER_API_KEY, OPENWEATHER_BASE_URL
from app.schemas import WeatherSnapshot


@dataclass
class UrgencyDecision:
    urgency_level: str
    urgency_score: float
    recommended_action: str
    estimated_time_to_loss_hours: int
    confidence_gate_passed: bool
    severity_gate_passed: bool
    weather: WeatherSnapshot
    spread_rate_per_day: float
    monitoring_instructions: str
    alert_message: str
    fallback_note: str | None = None


def fetch_weather(lat: float | None, lon: float | None) -> WeatherSnapshot:
    if lat is None or lon is None or not OPENWEATHER_API_KEY:
        return WeatherSnapshot(
            temperature_c=uniform(20.0, 36.0),
            humidity_pct=uniform(40.0, 90.0),
            rainfall_mm=uniform(0.0, 12.0),
            source="simulated",
        )

    params = {"lat": lat, "lon": lon, "appid": OPENWEATHER_API_KEY, "units": "metric"}
    response = requests.get(OPENWEATHER_BASE_URL, params=params, timeout=8)
    response.raise_for_status()
    data = response.json()

    rainfall = 0.0
    if "rain" in data:
        rainfall = float(data["rain"].get("1h", data["rain"].get("3h", 0.0)))

    return WeatherSnapshot(
        temperature_c=float(data["main"]["temp"]),
        humidity_pct=float(data["main"]["humidity"]),
        rainfall_mm=rainfall,
        source="openweathermap",
    )


def compute_urgency(
    confidence: float, infection_intensity: float, weather: WeatherSnapshot
) -> UrgencyDecision:
    confidence_gate_passed = confidence >= 0.70
    severity_gate_passed = infection_intensity >= 10.0

    if not confidence_gate_passed:
        return UrgencyDecision(
            urgency_level="MANUAL_REVIEW",
            urgency_score=0.0,
            recommended_action="Low confidence prediction. Send image for expert/manual review.",
            estimated_time_to_loss_hours=72,
            confidence_gate_passed=False,
            severity_gate_passed=severity_gate_passed,
            weather=weather,
            spread_rate_per_day=0.0,
            monitoring_instructions="Manual agronomist review required before treatment.",
            alert_message="Prediction confidence below 70%.",
        )

    if not severity_gate_passed:
        return UrgencyDecision(
            urgency_level="LOW",
            urgency_score=15.0,
            recommended_action="Mild infection. Monitor weekly and repeat scan in 3 days.",
            estimated_time_to_loss_hours=120,
            confidence_gate_passed=True,
            severity_gate_passed=False,
            weather=weather,
            spread_rate_per_day=4.0,
            monitoring_instructions="Monitor every 3 days and upload a fresh image weekly.",
            alert_message="Low urgency case. Continue monitoring.",
        )

    weather_risk = (
        (max(weather.humidity_pct - 55.0, 0.0) / 45.0) * 15.0
        + (max(weather.rainfall_mm - 2.0, 0.0) / 10.0) * 10.0
    )
    model_risk = min(infection_intensity, 100.0) * 0.70
    confidence_bonus = confidence * 5.0
    urgency_score = max(0.0, min(100.0, model_risk + weather_risk + confidence_bonus))

    if urgency_score >= 75:
        return UrgencyDecision(
            urgency_level="CRITICAL",
            urgency_score=urgency_score,
            recommended_action="Immediate intervention required; dispatch treatment within 24 hours.",
            estimated_time_to_loss_hours=24,
            confidence_gate_passed=True,
            severity_gate_passed=True,
            weather=weather,
            spread_rate_per_day=22.0,
            monitoring_instructions="Immediate treatment and field isolation. Re-check within 24 hours.",
            alert_message="Critical alert: potential rapid spread detected.",
        )
    if urgency_score >= 40:
        return UrgencyDecision(
            urgency_level="MODERATE",
            urgency_score=urgency_score,
            recommended_action="Start treatment within 3 days and isolate affected plants.",
            estimated_time_to_loss_hours=72,
            confidence_gate_passed=True,
            severity_gate_passed=True,
            weather=weather,
            spread_rate_per_day=11.0,
            monitoring_instructions="Treat within 3 days and monitor progression every 48 hours.",
            alert_message="Moderate alert: treatment window is 3 days.",
        )
    return UrgencyDecision(
        urgency_level="LOW",
        urgency_score=urgency_score,
        recommended_action="Monitor crop and treat preventively if spread increases.",
        estimated_time_to_loss_hours=96,
        confidence_gate_passed=True,
        severity_gate_passed=True,
        weather=weather,
        spread_rate_per_day=6.0,
        monitoring_instructions="Observe symptoms and rescan in 3 days.",
        alert_message="Low alert: preventive monitoring advised.",
    )
