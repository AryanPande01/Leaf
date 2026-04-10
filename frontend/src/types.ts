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

export type MarketplaceOffer = {
  seller: string
  title: string
  price_inr: number
  shipping_inr: number
  source: string
  location_hint: string
  link: string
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
  marketplace_offers: MarketplaceOffer[]
  marketplace_source: string
  supplier_reasoning: string
  reasoning_provider: string
  stock_available: boolean
  delivery_eta_hours: number
  spread_rate_per_day: number
  monitoring_instructions: string
  alert_message: string
  route_distance_km: number | null
  delivery_mode: string | null
  delivery_triggered: boolean
  geocoding_source: string
  destination_pincode: string | null
  order_status: string | null
  delivery_provider: string
  order_id: string | null
  fallback_note: string | null
}

export type ConnectivityStatusItem = {
  live: boolean
  mode: string
  detail: string
}

export type ConnectivityResponse = {
  backend: ConnectivityStatusItem
  integrations: {
    weather: ConnectivityStatusItem
    serpapi: ConnectivityStatusItem
    geocoding: ConnectivityStatusItem
    llm_reasoning: ConnectivityStatusItem
    shadowfax: ConnectivityStatusItem
    database: ConnectivityStatusItem
  }
  external_checks: Record<string, string>
}
