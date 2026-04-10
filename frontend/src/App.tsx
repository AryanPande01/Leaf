import { useMemo, useState, type FormEvent } from 'react'
import { analyzeLeaf, checkConnectivity } from './api'
import type { AnalysisResponse, ConnectivityResponse } from './types'

function App() {
  const [image, setImage] = useState<File | null>(null)
  const [lat, setLat] = useState('')
  const [lon, setLon] = useState('')
  const [loading, setLoading] = useState(false)
  const [gpsLoading, setGpsLoading] = useState(false)
  const [connectivityLoading, setConnectivityLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<AnalysisResponse | null>(null)
  const [connectivity, setConnectivity] = useState<ConnectivityResponse | null>(null)

  const previewUrl = useMemo(() => (image ? URL.createObjectURL(image) : ''), [image])

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    if (!image) {
      setError('Please upload a leaf image.')
      return
    }

    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const parsedLat = lat.trim() ? Number(lat) : undefined
      const parsedLon = lon.trim() ? Number(lon) : undefined
      const data = await analyzeLeaf(image, parsedLat, parsedLon)
      setResult(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed')
    } finally {
      setLoading(false)
    }
  }

  const onUseGps = async () => {
    if (!('geolocation' in navigator)) {
      setError('GPS not available on this device/browser.')
      return
    }

    setGpsLoading(true)
    setError(null)

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const nextLat = pos.coords.latitude
        const nextLon = pos.coords.longitude
        setLat(nextLat.toFixed(6))
        setLon(nextLon.toFixed(6))
        setGpsLoading(false)
      },
      (err) => {
        const msg =
          err.code === err.PERMISSION_DENIED
            ? 'Location permission denied. Enable location access and try again.'
            : err.code === err.POSITION_UNAVAILABLE
              ? 'Location unavailable. Try again outdoors or with better signal.'
              : 'Location request timed out. Please try again.'
        setError(msg)
        setGpsLoading(false)
      },
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 30000 },
    )
  }

  const onCheckConnectivity = async () => {
    setConnectivityLoading(true)
    setError(null)
    try {
      const data = await checkConnectivity()
      setConnectivity(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Connectivity check failed')
    } finally {
      setConnectivityLoading(false)
    }
  }

  return (
    <main className="container">
      <h1>Sankalp Leaf Intelligence Dashboard</h1>
      <p className="sub">Upload a crop leaf image to run MobileNetV2 + U-Net + urgency engine.</p>

      <form className="card" onSubmit={onSubmit}>
        <label className="label">
          Leaf image
          <input type="file" accept="image/*" onChange={(e) => setImage(e.target.files?.[0] ?? null)} />
        </label>
        <div className="grid">
          <label className="label">
            Latitude (optional)
            <input value={lat} onChange={(e) => setLat(e.target.value)} placeholder="e.g. 21.1458" />
          </label>
          <label className="label">
            Longitude (optional)
            <input value={lon} onChange={(e) => setLon(e.target.value)} placeholder="e.g. 79.0882" />
          </label>
        </div>
        <div style={{ display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'flex-start', marginBottom: 12 }}>
          <button type="button" onClick={onUseGps} disabled={gpsLoading || loading}>
            {gpsLoading ? 'Getting GPS…' : 'Use GPS'}
          </button>
          <button type="button" onClick={onCheckConnectivity} disabled={connectivityLoading || loading}>
            {connectivityLoading ? 'Checking…' : 'Check connectivity'}
          </button>
          <span style={{ color: '#9dc1b5', fontSize: 14 }}>
            Use GPS to fill coordinates, connectivity to verify all APIs.
          </span>
        </div>
        <button disabled={loading}>{loading ? 'Analyzing...' : 'Analyze leaf'}</button>
      </form>

      {previewUrl && (
        <section className="card">
          <h2>Uploaded image</h2>
          <img src={previewUrl} alt="Leaf preview" className="preview" />
        </section>
      )}

      {error && <p className="error">{error}</p>}

      {connectivity && (
        <section className="card">
          <h2>Integration connectivity status</h2>
          <p><strong>Backend:</strong> {connectivity.backend.live ? 'Live' : 'Down'} ({connectivity.backend.mode}) - {connectivity.backend.detail}</p>
          <p><strong>Weather API:</strong> {connectivity.integrations.weather.live ? 'Live' : 'Fallback'} ({connectivity.integrations.weather.mode}) - {connectivity.integrations.weather.detail}</p>
          <p><strong>SerpAPI:</strong> {connectivity.integrations.serpapi.live ? 'Live' : 'Fallback'} ({connectivity.integrations.serpapi.mode}) - {connectivity.integrations.serpapi.detail}</p>
          <p><strong>Geocoding API:</strong> {connectivity.integrations.geocoding.live ? 'Live' : 'Fallback'} ({connectivity.integrations.geocoding.mode}) - {connectivity.integrations.geocoding.detail}</p>
          <p><strong>LLM Reasoning:</strong> {connectivity.integrations.llm_reasoning.live ? 'Live' : 'Fallback'} ({connectivity.integrations.llm_reasoning.mode}) - {connectivity.integrations.llm_reasoning.detail}</p>
          <p><strong>Shadowfax:</strong> {connectivity.integrations.shadowfax.live ? 'Live' : 'Fallback'} ({connectivity.integrations.shadowfax.mode}) - {connectivity.integrations.shadowfax.detail}</p>
          <p><strong>Database:</strong> {connectivity.integrations.database.live ? 'Live' : 'Fallback'} ({connectivity.integrations.database.mode}) - {connectivity.integrations.database.detail}</p>
          {Object.keys(connectivity.external_checks).length > 0 && (
            <p><strong>External reachability:</strong> {Object.entries(connectivity.external_checks).map(([k, v]) => `${k}: ${v}`).join(' | ')}</p>
          )}
        </section>
      )}

      {result && (
        <section className="results">
          <article className="card">
            <h2>Disease detection</h2>
            <p><strong>Class:</strong> {result.disease_class}</p>
            <p><strong>Confidence:</strong> {(result.confidence * 100).toFixed(2)}%</p>
            <p><strong>Confidence gate (&gt;70%):</strong> {result.confidence_gate_passed ? 'Pass' : 'Fail'}</p>
          </article>

          <article className="card">
            <h2>Segmentation severity</h2>
            <p><strong>Infection intensity:</strong> {result.infection_intensity.toFixed(2)}%</p>
            <p><strong>Severity gate (&gt;10%):</strong> {result.severity_gate_passed ? 'Pass' : 'Low urgency monitor'}</p>
          </article>

          <article className="card">
            <h2>Urgency engine</h2>
            <p><strong>Urgency level:</strong> {result.urgency_level}</p>
            <p><strong>Urgency score:</strong> {result.urgency_score.toFixed(2)}</p>
            <p><strong>Spread rate/day:</strong> {result.spread_rate_per_day.toFixed(1)}%</p>
            <p><strong>Time-to-loss:</strong> {result.estimated_time_to_loss_hours} hours</p>
            <p><strong>Alert:</strong> {result.alert_message}</p>
            <p><strong>Action:</strong> {result.recommended_action}</p>
            <p><strong>Monitoring:</strong> {result.monitoring_instructions}</p>
          </article>

          <article className="card">
            <h2>Cure / Treatment</h2>
            <p><strong>Treatment plan:</strong> {result.treatment_plan}</p>
            <p><strong>Treatment window:</strong> {result.treatment_window_hours} hours</p>
            <p><strong>Products:</strong> {result.treatment_products.join(', ')}</p>
          </article>

          <article className="card">
            <h2>Delivery workflow</h2>
            <p><strong>Delivery triggered:</strong> {result.delivery_triggered ? 'Yes' : 'No'}</p>
            <p><strong>Delivery provider:</strong> {result.delivery_provider}</p>
            <p><strong>Geocoding source:</strong> {result.geocoding_source}</p>
            <p><strong>Delivery ETA:</strong> {result.delivery_eta_hours.toFixed(1)} hours</p>
            <p><strong>Delivery mode:</strong> {result.delivery_mode ?? 'Not triggered'}</p>
            <p><strong>Destination pincode:</strong> {result.destination_pincode ?? 'Not resolved'}</p>
            <p><strong>Order status:</strong> {result.order_status ?? 'Not triggered'}</p>
            <p><strong>Order ID:</strong> {result.order_id ?? 'Not triggered'}</p>
            <p><strong>Route distance:</strong> {result.route_distance_km ? `${result.route_distance_km.toFixed(1)} km` : 'Not computed'}</p>
          </article>

          <article className="card">
            <h2>Weather + sourcing</h2>
            <p><strong>Weather source:</strong> {result.weather.source}</p>
            <p><strong>Temp:</strong> {result.weather.temperature_c.toFixed(1)} C</p>
            <p><strong>Humidity:</strong> {result.weather.humidity_pct.toFixed(1)}%</p>
            <p><strong>Rainfall:</strong> {result.weather.rainfall_mm.toFixed(1)} mm</p>
            <p><strong>Stock available:</strong> {result.stock_available ? 'Yes' : 'No'}</p>
            {result.supplier && (
              <>
                <p><strong>Supplier:</strong> {result.supplier.name}</p>
                <p><strong>Price:</strong> INR {result.supplier.unit_price_inr.toFixed(0)} / unit</p>
                <p><strong>Distance:</strong> {result.supplier.distance_km.toFixed(1)} km</p>
                <p><strong>Why this supplier:</strong> {result.supplier_reasoning?.trim() ? result.supplier_reasoning : 'Reasoning unavailable.'}</p>
              </>
            )}
            {result.fallback_note && <p><strong>Note:</strong> {result.fallback_note}</p>}
          </article>

          <article className="card">
            <h2>Marketplace + AI supplier reasoning</h2>
            <p><strong>LLM provider:</strong> {result.reasoning_provider}</p>
            <p><strong>Marketplace source:</strong> {result.marketplace_source}</p>
            <p><strong>Decision:</strong> {result.supplier_reasoning}</p>
            {result.marketplace_offers.length === 0 && <p>No offers available.</p>}
            {result.marketplace_offers.map((offer, idx) => (
              <p key={`${offer.seller}-${idx}`}>
                <strong>{offer.seller}:</strong> {offer.title} - INR {(offer.price_inr + offer.shipping_inr).toFixed(0)} ({offer.location_hint || 'location n/a'})
              </p>
            ))}
          </article>
        </section>
      )}
    </main>
  )
}

export default App
