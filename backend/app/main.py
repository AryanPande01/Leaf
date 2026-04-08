from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.config import FRONTEND_ORIGIN
from app.schemas import AnalysisResponse
from app.services.inference import ModelService
from app.services.resource import schedule_delivery, source_supplier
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
    supplier, stock_available = source_supplier(decision.urgency_level)
    route_distance_km, delivery_mode, order_status, order_id = schedule_delivery(
        decision.urgency_level, lat, lon, supplier
    )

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
        stock_available=stock_available,
        delivery_eta_hours=round(delivery_eta_hours, 2),
        spread_rate_per_day=decision.spread_rate_per_day,
        monitoring_instructions=decision.monitoring_instructions,
        alert_message=decision.alert_message,
        route_distance_km=route_distance_km,
        delivery_mode=delivery_mode,
        delivery_triggered=bool(order_status),
        order_status=order_status,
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
