from __future__ import annotations

from dataclasses import dataclass

import requests

from app.config import SERPAPI_API_KEY
from app.schemas import MarketplaceOffer, Supplier


@dataclass
class MarketplaceDecision:
    offers: list[MarketplaceOffer]
    supplier: Supplier | None
    stock_available: bool


def _parse_price(raw: str | float | int | None) -> float:
    if raw is None:
        return 0.0
    if isinstance(raw, (int, float)):
        return float(raw)
    digits = "".join(ch for ch in str(raw) if ch.isdigit() or ch == ".")
    return float(digits) if digits else 0.0


def fetch_offers(cure_name: str, lat: float | None, lon: float | None) -> list[MarketplaceOffer]:
    mock_offers = [
        MarketplaceOffer(
            seller="AgroKart",
            title=f"{cure_name} 1kg pack",
            price_inr=325.0,
            shipping_inr=35.0,
            source="mock",
            location_hint="Nagpur",
            link="https://example.com/agrokart",
        ),
        MarketplaceOffer(
            seller="FarmInput Store",
            title=f"{cure_name} 500g x2",
            price_inr=340.0,
            shipping_inr=20.0,
            source="mock",
            location_hint="Wardha",
            link="https://example.com/farminput",
        ),
    ]
    if not SERPAPI_API_KEY:
        return mock_offers

    query = cure_name if lat is None or lon is None else f"{cure_name} near {lat},{lon}"
    try:
        response = requests.get(
            "https://serpapi.com/search.json",
            params={"engine": "google_shopping", "q": query, "api_key": SERPAPI_API_KEY, "hl": "en", "gl": "in"},
            timeout=12,
        )
        response.raise_for_status()
        data = response.json()
        shopping = data.get("shopping_results", [])[:10]
    except Exception:  # noqa: BLE001
        return mock_offers

    offers: list[MarketplaceOffer] = []
    for item in shopping:
        offers.append(
            MarketplaceOffer(
                seller=item.get("source", "Unknown"),
                title=item.get("title", cure_name),
                price_inr=_parse_price(item.get("price")),
                shipping_inr=_parse_price(item.get("shipping")),
                source="serpapi",
                location_hint=item.get("delivery", "") or item.get("extensions", [""])[0],
                link=item.get("link", ""),
            )
        )
    return offers


def choose_supplier_from_offers(offers: list[MarketplaceOffer], urgency_level: str) -> tuple[Supplier | None, bool]:
    if not offers:
        return None, False
    best = min(offers, key=lambda x: x.price_inr + x.shipping_inr)
    eta = 8.0 if urgency_level == "CRITICAL" else 20.0 if urgency_level == "MODERATE" else 36.0
    supplier = Supplier(
        name=best.seller,
        stock_units=100,
        unit_price_inr=best.price_inr,
        distance_km=10.0,
        eta_hours=eta,
    )
    return supplier, True
