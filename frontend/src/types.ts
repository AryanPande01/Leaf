export type WeatherSnapshot = {
  temperature_c: number
  humidity_pct: number
  rainfall_mm: number
  source: string
}

export type Supplier = {
  name: string
  stock_units: number
  unit_price_inr: number
  distance_km: number
  eta_hours: number
}

export type AnalysisResponse = {
  disease_class: string
  confidence: number
  confidence_gate_passed: boolean
  infection_intensity: number
  severity_gate_passed: boolean
  urgency_level: string
  urgency_score: number
  recommended_action: string
  treatment_plan: string
  treatment_products: string[]
  treatment_window_hours: number
  estimated_time_to_loss_hours: number
  weather: WeatherSnapshot
  supplier: Supplier | null
  stock_available: boolean
  delivery_eta_hours: number
  spread_rate_per_day: number
  monitoring_instructions: string
  alert_message: string
  route_distance_km: number | null
  delivery_mode: string | null
  delivery_triggered: boolean
  order_status: string | null
  order_id: string | null
  fallback_note: string | null
}
