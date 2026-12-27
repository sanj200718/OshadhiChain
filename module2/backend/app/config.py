import os

SECRET = os.getenv("JWT_SECRET", "change-me-in-production")
DB_URL = os.getenv("DB_URL", "sqlite:///./oshadhichain.db")  # e.g. postgresql+psycopg2://user:pw@host/db
# Address of the website that handlers/consumers open. The QR code points here.
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
TOKEN_HOURS = 12

# Supply-chain order. A handler may not appear "earlier" than the previous one.
ROLES = ["collector", "trader", "processor", "manufacturer"]

# Fraud-check tuning (adjust after testing with real Ashwagandha photos)
PHOTO_HAMMING_LIMIT = int(os.getenv("PHOTO_HAMMING_LIMIT", "18"))   # pHash distance, 0-64
PHOTO_COLOR_MIN_SIM = float(os.getenv("PHOTO_COLOR_MIN_SIM", "0.45"))  # colour histogram similarity, 0-1
MAX_WEIGHT_LOSS_PCT = float(os.getenv("MAX_WEIGHT_LOSS_PCT", "8"))
MAX_WEIGHT_GAIN_PCT = float(os.getenv("MAX_WEIGHT_GAIN_PCT", "2"))
