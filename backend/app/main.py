from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import requests

from app.config import (
    ANTHROPIC_API_KEY,
    FRONTEND_ORIGIN,
    GOOGLE_GEOCODING_API_KEY,
    MONGODB_URI,
    OPENAI_API_KEY,
    OPENWEATHER_API_KEY,
    SERPAPI_API_KEY,
    SHADOWFAX_API_BASE_URL,
    SHADOWFAX_API_KEY,
)
from app.schemas import AnalysisResponse
from app.services.inference import ModelService
from app.services.marketplace import choose_supplier_from_offers, fetch_offers
from app.services.geocode_delivery import create_shadowfax_order, gps_to_pincode
from app.services.resource import schedule_delivery
from app.services.reasoning import supplier_reasoning
from app.services.storage import AnalysisStore
from app.services.treatment import build_treatment
from app.services.urgency import compute_urgency, fetch_weather

app = FastAPI(title="Leaf Disease Detection and Urgency API", version="1.0.0")
model_service = ModelService()
analysis_store = AnalysisStore()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/history")
def history(limit: int = 20) -> dict[str, object]:
    return {"items": analysis_store.recent(max(1, min(limit, 100)))}


@app.get("/api/connectivity")
def connectivity() -> dict[str, object]:
    def ok(status: bool, mode: str, detail: str) -> dict[str, str | bool]:
        return {"live": status, "mode": mode, "detail": detail}

    weather_status = ok(
        bool(OPENWEATHER_API_KEY),
        "live" if OPENWEATHER_API_KEY else "mock",
        "OpenWeatherMap key configured." if OPENWEATHER_API_KEY else "Missing key; simulated weather in use.",
    )
    serp_status = ok(
        bool(SERPAPI_API_KEY),
        "live" if SERPAPI_API_KEY else "mock",
        "SerpAPI key configured." if SERPAPI_API_KEY else "Missing key; mock offers in use.",
    )
    geo_status = ok(
        bool(GOOGLE_GEOCODING_API_KEY),
        "live" if GOOGLE_GEOCODING_API_KEY else "mock",
        "Google Geocoding key configured."
        if GOOGLE_GEOCODING_API_KEY
        else "Missing key; mock pincode in use.",
    )
    llm_live = bool(ANTHROPIC_API_KEY or OPENAI_API_KEY)
    llm_provider = "claude" if ANTHROPIC_API_KEY else "gpt4o" if OPENAI_API_KEY else "rule_based"
    llm_status = ok(
        llm_live,
        llm_provider,
        "LLM key configured." if llm_live else "No LLM key; rule-based reasoning in use.",
    )
    shadowfax_live = bool(SHADOWFAX_API_BASE_URL and SHADOWFAX_API_KEY)
    shadowfax_status = ok(
        shadowfax_live,
        "live" if shadowfax_live else "mock",
        "Shadowfax API configured." if shadowfax_live else "Missing config; mock order scheduling in use.",
    )
    db_status = ok(
        bool(MONGODB_URI),
        "mongodb" if MONGODB_URI else "local_jsonl",
        "MongoDB URI configured." if MONGODB_URI else "MongoDB not configured; local JSONL storage in use.",
    )

    # Lightweight external reachability checks only when configured.
    external_checks: dict[str, str] = {}
    if SERPAPI_API_KEY:
        try:
            resp = requests.get(
                "https://serpapi.com/search.json",
                params={"engine": "google_shopping", "q": "mancozeb", "api_key": SERPAPI_API_KEY, "hl": "en", "gl": "in"},
                timeout=6,
            )
            external_checks["serpapi"] = "reachable" if resp.ok else f"http_{resp.status_code}"
        except Exception:  # noqa: BLE001
            external_checks["serpapi"] = "unreachable"
    if GOOGLE_GEOCODING_API_KEY:
        try:
            resp = requests.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"latlng": "21.1458,79.0882", "key": GOOGLE_GEOCODING_API_KEY},
                timeout=6,
            )
            external_checks["google_geocoding"] = "reachable" if resp.ok else f"http_{resp.status_code}"
        except Exception:  # noqa: BLE001
            external_checks["google_geocoding"] = "unreachable"

    return {
        "backend": ok(True, "live", "Backend API is running."),
        "integrations": {
            "weather": weather_status,
            "serpapi": serp_status,
            "geocoding": geo_status,
            "llm_reasoning": llm_status,
            "shadowfax": shadowfax_status,
            "database": db_status,
        },
        "external_checks": external_checks,
    }


@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze_leaf(
    image: UploadFile = File(...),
    lat: float | None = Form(default=None),
    lon: float | None = Form(default=None),
) -> AnalysisResponse:
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload a valid image file.")

    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")

    try:
        inference = model_service.predict(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Inference failed: {exc}") from exc

    try:
        weather = fetch_weather(lat, lon)
        weather_note = None
    except Exception:  # noqa: BLE001
        weather = fetch_weather(None, None)
        weather_note = "OpenWeatherMap unavailable; simulated weather used."

    decision = compute_urgency(inference.confidence, inference.infection_intensity, weather)
    treatment = build_treatment(inference.disease_class, decision.urgency_level)
    offers = fetch_offers(treatment.treatment_products[0], lat, lon)
    marketplace_source = "serpapi" if offers and all(o.source == "serpapi" for o in offers) else "mock"
    supplier, stock_available = choose_supplier_from_offers(offers, decision.urgency_level)
    reasoning, reasoning_provider = supplier_reasoning(
        inference.disease_class, treatment.treatment_products[0], lat, lon, offers
    )
    route_distance_km, delivery_mode, order_status, order_id = schedule_delivery(
        decision.urgency_level, lat, lon, supplier
    )
    destination_pincode, geocoding_source = gps_to_pincode(lat, lon)
    delivery_provider = "none"
    if decision.urgency_level in {"MODERATE", "CRITICAL"} and supplier is not None:
        sf_order_id, sf_status, sf_provider = create_shadowfax_order(
            destination_pincode, decision.urgency_level, supplier.name
        )
        order_id = sf_order_id or order_id
        order_status = sf_status or order_status
        delivery_provider = sf_provider

    delivery_eta_hours = supplier.eta_hours if supplier else 48.0
    fallback_note = decision.fallback_note or weather_note
    if not stock_available:
        fallback_note = (fallback_note + " " if fallback_note else "") + "No local stock found; suggest nearest city."

    response = AnalysisResponse(
        disease_class=inference.disease_class,
        confidence=round(inference.confidence, 4),
        confidence_gate_passed=decision.confidence_gate_passed,
        infection_intensity=round(inference.infection_intensity, 2),
        severity_gate_passed=decision.severity_gate_passed,
        urgency_level=decision.urgency_level,
        urgency_score=round(decision.urgency_score, 2),
        recommended_action=decision.recommended_action,
        treatment_plan=treatment.treatment_plan,
        treatment_products=treatment.treatment_products,
        treatment_window_hours=treatment.treatment_window_hours,
        estimated_time_to_loss_hours=decision.estimated_time_to_loss_hours,
        weather=decision.weather,
        supplier=supplier,
        marketplace_offers=offers,
        marketplace_source=marketplace_source,
        supplier_reasoning=reasoning,
        reasoning_provider=reasoning_provider,
        stock_available=stock_available,
        delivery_eta_hours=round(delivery_eta_hours, 2),
        spread_rate_per_day=decision.spread_rate_per_day,
        monitoring_instructions=decision.monitoring_instructions,
        alert_message=decision.alert_message,
        route_distance_km=route_distance_km,
        delivery_mode=delivery_mode,
        delivery_triggered=bool(order_status),
        geocoding_source=geocoding_source,
        destination_pincode=destination_pincode,
        order_status=order_status,
        delivery_provider=delivery_provider,
        order_id=order_id,
        fallback_note=fallback_note,
    )
    analysis_store.save(
        {
            "disease_class": response.disease_class,
            "confidence": response.confidence,
            "infection_intensity": response.infection_intensity,
            "urgency_level": response.urgency_level,
            "supplier": response.supplier.model_dump() if response.supplier else None,
            "delivery_eta_hours": response.delivery_eta_hours,
            "treatment_plan": response.treatment_plan,
            "order_status": response.order_status,
            "delivery_mode": response.delivery_mode,
        }
    )
    return response
