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


class MarketplaceOffer(BaseModel):
    seller: str
    title: str
    price_inr: float
    shipping_inr: float
    source: str
    location_hint: str
    link: str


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
    marketplace_offers: list[MarketplaceOffer]
    marketplace_source: str
    supplier_reasoning: str
    reasoning_provider: str
    stock_available: bool
    delivery_eta_hours: float
    spread_rate_per_day: float
    monitoring_instructions: str
    alert_message: str
    route_distance_km: float | None = None
    delivery_mode: str | None = None
    delivery_triggered: bool
    geocoding_source: str
    destination_pincode: str | None = None
    order_status: str | None = None
    delivery_provider: str
    order_id: str | None = None
    fallback_note: str | None = None
