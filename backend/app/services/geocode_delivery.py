from __future__ import annotations

import requests

from app.config import GOOGLE_GEOCODING_API_KEY, SHADOWFAX_API_BASE_URL, SHADOWFAX_API_KEY


def gps_to_pincode(lat: float | None, lon: float | None) -> tuple[str | None, str]:
    if lat is None or lon is None:
        return None, "none"
    if not GOOGLE_GEOCODING_API_KEY:
        return "440001", "mock"

    try:
        response = requests.get(
            "https://maps.googleapis.com/maps/api/geocode/json",
            params={"latlng": f"{lat},{lon}", "key": GOOGLE_GEOCODING_API_KEY},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        for result in data.get("results", []):
            for comp in result.get("address_components", []):
                if "postal_code" in comp.get("types", []):
                    return comp.get("long_name"), "google"
    except Exception:  # noqa: BLE001
        return "440001", "mock"
    return None, "none"


def create_shadowfax_order(
    pincode: str | None, urgency_level: str, supplier_name: str | None
) -> tuple[str | None, str | None, str]:
    if not pincode:
        return None, None, "none"
    if not SHADOWFAX_API_BASE_URL or not SHADOWFAX_API_KEY:
        return f"SFX-{pincode}-{urgency_level[:3]}", "SCHEDULED", "shadowfax_mock"

    payload = {
        "destination_pincode": pincode,
        "priority": urgency_level,
        "pickup_partner": supplier_name or "Marketplace Supplier",
    }
    response = requests.post(
        f"{SHADOWFAX_API_BASE_URL.rstrip('/')}/orders",
        headers={"Authorization": f"Bearer {SHADOWFAX_API_KEY}", "Content-Type": "application/json"},
        json=payload,
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()
    return data.get("order_id"), data.get("status", "SCHEDULED"), "shadowfax"
