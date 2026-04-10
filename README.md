# Sankalp Leaf Disease Web App

This web app follows your architecture:
- React frontend dashboard
- FastAPI backend
- OpenCV preprocessing
- TensorFlow/Keras inference with:
  - `plantvillage_mobilenetv2.keras` (38-class disease classification)
  - `leaf_disease_unet.keras` (infection segmentation/intensity)
- Urgency modeling engine
- Weather enrichment (OpenWeatherMap)
- Supplier sourcing + delivery ETA simulation
- Delivery workflow simulation (order id, route distance, mode, status)
- History storage:
  - MongoDB (if `MONGODB_URI` is configured)
  - local JSONL fallback at `backend/data/history.jsonl`

## Folder Structure

- `backend/app/main.py`: API routes
- `backend/app/services/inference.py`: OpenCV + model inference
- `backend/app/services/urgency.py`: confidence/severity gates + urgency score
- `backend/app/services/resource.py`: supplier ranking
- `frontend/src/App.tsx`: upload + dashboard UI

## Local Run (Recommended)

### 1) Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
cp .env.example .env
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend runs at `http://localhost:8000`.

Quick check:

```bash
curl http://127.0.0.1:8000/api/health
```

Expected response: `{"status":"ok"}`

### 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` and proxies `/api` to backend.

## Environment Keys

Edit `backend/.env`:
- `OPENWEATHER_API_KEY=<your_key>`
- `SERPAPI_API_KEY=<your_key>`
- `GOOGLE_GEOCODING_API_KEY=<your_key>`
- `ANTHROPIC_API_KEY=<your_key>` (or `OPENAI_API_KEY`)
- `SHADOWFAX_API_BASE_URL=<your_base_url>`
- `SHADOWFAX_API_KEY=<your_key>`

If any API key is missing/unavailable, backend gracefully falls back to mock mode.

## Docker Run

```bash
docker compose up --build
```

## API

- `GET /api/health`
- `GET /api/history?limit=20`
- `POST /api/analyze` with:
  - `image` (multipart file, required)
  - `lat` (optional)
  - `lon` (optional)

## What You Should See In UI

- Urgency section: urgency level, score, spread rate, monitoring instructions
- Cure/Treatment section: treatment plan, products, treatment window
- Delivery workflow section: triggered flag, mode, order status/id, route, ETA
- Marketplace + AI reasoning section:
  - SerpAPI Google Shopping offers
  - AI supplier reasoning (cost + proximity) using Claude API when configured
  - GPS to pincode conversion for delivery handoff
