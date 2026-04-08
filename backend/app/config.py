from pathlib import Path
import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # noqa: BLE001
    # Allow app startup even when python-dotenv is unavailable.
    pass

BASE_DIR = Path(__file__).resolve().parents[2]
MOBILENET_MODEL_PATH = BASE_DIR / "plantvillage_mobilenetv2.keras"
UNET_MODEL_PATH = BASE_DIR / "leaf_disease_unet.keras"

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
OPENWEATHER_BASE_URL = os.getenv(
    "OPENWEATHER_BASE_URL", "https://api.openweathermap.org/data/2.5/weather"
)
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
MONGODB_URI = os.getenv("MONGODB_URI", "")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "sankalp_ai")
