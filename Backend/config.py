
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the Backend folder
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# GROQ API
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "openai/gpt-oss-20b")

# HUGGING FACE
HF_TOKEN = os.getenv("HF_TOKEN")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2"
)

# POSTGRESQL DATABASE
DATABASE_URL = os.getenv("DATABASE_URL")

# JWT AUTHENTICATION
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60)
)

# SMTP email verification
SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", SMTP_USERNAME)
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() == "true"
SMTP_USE_SSL = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
OTP_EXPIRY_MINUTES = int(os.getenv("OTP_EXPIRY_MINUTES", 10))
OTP_RESEND_SECONDS = int(os.getenv("OTP_RESEND_SECONDS", 60))
OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", 5))

# FRONTEND
FRONTEND_URL = os.getenv(
    "FRONTEND_URL", "http://localhost:5173"
)

STOCK_API_KEY = os.getenv("STOCK_API_KEY")

# FILE STORAGE
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "storage/uploads")
INDEX_DIR = os.getenv("INDEX_DIR", "storage/faiss_indexes")

# Create storage directories
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(INDEX_DIR, exist_ok=True)

# VALIDATION
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from .env")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing from .env")

if not SECRET_KEY:
    raise ValueError("SECRET_KEY is missing from .env")
