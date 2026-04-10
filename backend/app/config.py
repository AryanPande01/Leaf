from pathlib import Path
import os

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = Path(__file__).resolve().parents[2]

try:
    from dotenv import load_dotenv

    # Load backend env files first (where you are editing keys),
    # then project-root env files as optional fallback.
    load_dotenv(BACKEND_DIR / ".env")
    load_dotenv(BACKEND_DIR / ".env.example")
    load_dotenv(PROJECT_DIR / ".env")
    load_dotenv(PROJECT_DIR / ".env.example")
except Exception:  # noqa: BLE001
    # Allow app startup even when python-dotenv is unavailable.
    pass

MOBILENET_MODEL_PATH = PROJECT_DIR / "plantvillage_mobilenetv2.keras"
UNET_MODEL_PATH = PROJECT_DIR / "leaf_disease_unet.keras"

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
OPENWEATHER_BASE_URL = os.getenv(
    "OPENWEATHER_BASE_URL", "https://api.openweathermap.org/data/2.5/weather"
)
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
MONGODB_URI = os.getenv("MONGODB_URI", "")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "sankalp_ai")
SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "")
GOOGLE_GEOCODING_API_KEY = os.getenv("GOOGLE_GEOCODING_API_KEY", "")
SHADOWFAX_API_BASE_URL = os.getenv("SHADOWFAX_API_BASE_URL", "")
SHADOWFAX_API_KEY = os.getenv("SHADOWFAX_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
