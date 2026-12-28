import os


def _db_url() -> str:
    url = os.getenv("DB_URL") or os.getenv("DATABASE_URL") or "sqlite:///./oshadhichain.db"
    # Hosts (Render, Railway, Heroku) give "postgres://..." or "postgresql://..."; SQLAlchemy needs a driver name.
    for old in ("postgres://", "postgresql://"):
        if url.startswith(old):
            url = "postgresql+psycopg2://" + url[len(old):]
    return url


def _public_url() -> str:
    """Address people open (the QR code points here). Auto-detected on common hosts."""
    if os.getenv("FRONTEND_URL"):
        return os.environ["FRONTEND_URL"].rstrip("/")
    if os.getenv("CODESPACE_NAME") and os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"):  # GitHub Codespaces
        return f"https://{os.environ['CODESPACE_NAME']}-8000.{os.environ['GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN']}"
    if os.getenv("RENDER_EXTERNAL_URL"):                                                      # Render
        return os.environ["RENDER_EXTERNAL_URL"].rstrip("/")
    if os.getenv("RAILWAY_PUBLIC_DOMAIN"):                                                    # Railway
        return "https://" + os.environ["RAILWAY_PUBLIC_DOMAIN"]
    return "http://localhost:5173"


DEFAULT_SECRET = "change-me-in-production"
SECRET = os.getenv("JWT_SECRET", DEFAULT_SECRET)
DB_URL = _db_url()
FRONTEND_URL = _public_url()
TOKEN_HOURS = 12
MAX_PHOTO_MB = 10

# Supply-chain order. A handler may not appear "earlier" than the previous one.
ROLES = ["collector", "trader", "processor", "manufacturer"]

# Fraud-check tuning. Calibrate with real photos: python tools/calibrate_photos.py <folder>
PHOTO_HAMMING_LIMIT = int(os.getenv("PHOTO_HAMMING_LIMIT", "18"))      # pHash distance, 0-64
PHOTO_COLOR_MIN_SIM = float(os.getenv("PHOTO_COLOR_MIN_SIM", "0.45"))  # colour histogram similarity, 0-1
# How the two scores are combined: "and" (both must disagree - fewest false alarms), "or" (either),
# "color" (colour only), "shape" (shape only). The calibration tool picks the best one for your photos.
PHOTO_RULE = os.getenv("PHOTO_RULE", "and").lower()
MAX_WEIGHT_LOSS_PCT = float(os.getenv("MAX_WEIGHT_LOSS_PCT", "8"))
MAX_WEIGHT_GAIN_PCT = float(os.getenv("MAX_WEIGHT_GAIN_PCT", "2"))
