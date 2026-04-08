from pydantic import BaseModel


class WeatherSnapshot(BaseModel):
    temperature_c: float
    humidity_pct: float
    rainfall_mm: float
    source: str


class Supplier(BaseModel):
    name: str
    stock_units: int
    unit_price_inr: float
    distance_km: float
    eta_hours: float


class AnalysisResponse(BaseModel):
    disease_class: str
    confidence: float
    confidence_gate_passed: bool
    infection_intensity: float
    severity_gate_passed: bool
    urgency_level: str
    urgency_score: float
    recommended_action: str
    treatment_plan: str
    treatment_products: list[str]
    treatment_window_hours: int
    estimated_time_to_loss_hours: int
    weather: WeatherSnapshot
    supplier: Supplier | None
    stock_available: bool
    delivery_eta_hours: float
    spread_rate_per_day: float
    monitoring_instructions: str
    alert_message: str
    route_distance_km: float | None = None
    delivery_mode: str | None = None
    delivery_triggered: bool
    order_status: str | None = None
    order_id: str | None = None
    fallback_note: str | None = None
