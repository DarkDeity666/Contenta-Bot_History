import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
MODELS_DIR = ASSETS_DIR / "models"
OUTPUT_DIR = BASE_DIR / "output"
JOBS_DIR = OUTPUT_DIR / "jobs"
FLOW_PROFILES_DIR = BASE_DIR / ".flow_profiles"

for d in (ASSETS_DIR, MODELS_DIR, OUTPUT_DIR, JOBS_DIR, FLOW_PROFILES_DIR):
    d.mkdir(parents=True, exist_ok=True)

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
YOUTUBE_CLIENT_SECRET_FILE = os.getenv("YOUTUBE_CLIENT_SECRET_FILE", str(BASE_DIR / "client_secret.json"))

STUDIO_PORT = int(os.getenv("STUDIO_PORT", 54880))
FLOW_SERVER_PORT = int(os.getenv("FLOW_SERVER_PORT", 54881))
YOUTUBE_SERVER_PORT = int(os.getenv("YOUTUBE_SERVER_PORT", 54882))
OAUTH_REDIRECT_PORT = int(os.getenv("OAUTH_REDIRECT_PORT", 54892))
FLOW_CDP_PORT = int(os.getenv("FLOW_CDP_PORT", 54895))

FLOW_SERVER_URL = os.getenv("FLOW_SERVER_URL", f"http://127.0.0.1:{FLOW_SERVER_PORT}")
YOUTUBE_SERVER_URL = os.getenv("YOUTUBE_SERVER_URL", f"http://127.0.0.1:{YOUTUBE_SERVER_PORT}")

MAX_SHORTS_PER_DAY = 5
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30
TARGET_LUFS = -14.5
CEIL_DBTP = -1.2
