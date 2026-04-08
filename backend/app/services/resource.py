from app.schemas import Supplier


SUPPLIERS = [
    {"name": "AgroChem Nagpur", "stock_units": 120, "unit_price_inr": 340.0, "distance_km": 4.5},
    {"name": "GreenLeaf Inputs", "stock_units": 80, "unit_price_inr": 300.0, "distance_km": 11.0},
    {"name": "CropCare Hub", "stock_units": 0, "unit_price_inr": 280.0, "distance_km": 17.0},
]


def source_supplier(urgency_level: str) -> tuple[Supplier | None, bool]:
    if urgency_level not in {"MODERATE", "CRITICAL"}:
        return None, True

    candidates = [s for s in SUPPLIERS if s["stock_units"] > 0]
    if not candidates:
        return None, False

    candidates.sort(key=lambda x: (x["unit_price_inr"] + x["distance_km"] * 4.0))
    chosen = candidates[0]
    base_hours = 6.0 if urgency_level == "CRITICAL" else 18.0 if urgency_level == "MODERATE" else 36.0
    eta = max(2.0, base_hours + chosen["distance_km"] * 0.6)
    return (
        Supplier(
            name=chosen["name"],
            stock_units=chosen["stock_units"],
            unit_price_inr=chosen["unit_price_inr"],
            distance_km=chosen["distance_km"],
            eta_hours=eta,
        ),
        True,
    )


def schedule_delivery(
    urgency_level: str, lat: float | None, lon: float | None, supplier: Supplier | None
) -> tuple[float | None, str | None, str | None, str | None]:
    if supplier is None:
        return None, None, None, None
    route_distance = supplier.distance_km + (2.0 if lat is not None and lon is not None else 5.0)
    mode = "DRONE" if urgency_level == "CRITICAL" and route_distance <= 25 else "MANUAL_DELIVERY"
    status = "SCHEDULED"
    order_id = f"ORD-{urgency_level[:3]}-{int(route_distance * 100):04d}"
    return route_distance, mode, status, order_id
