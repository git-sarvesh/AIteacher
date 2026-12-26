import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Application settings
APP_NAME = "AI Teacher API"
APP_VERSION = "0.1.0"
DEBUG = os.getenv("AI_TEACHER_DEBUG", "False").lower() == "True"

# Server settings
HOST = os.getenv("AI_TEACHER_HOST", "0.0.0.0")
PORT = int(os.getenv("AI_TEACHER_PORT", "8000"))

# API settings
API_V1_STR = "/api/v1"
PROJECTS_URL = f"{HOST}:{PORT}{API_V1_STR}"

# Ollama settings
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("AI_MODEL", "phi3:medium")

# Database settings
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://ai_teacher:ai_teacher_password@localhost:5432/ai_teacher")
POOL_SIZE = int(os.getenv("POOL_SIZE", "5"))
MAX_OVERFLOW = int(os.getenv("MAX_OVERFLOW", "10"))
POOL_TIMEOUT = int(os.getenv("POOL_TIMEOUT", "30"))
DB_ECHO = os.getenv("DB_ECHO", "False").lower() == "True"

# Security settings
SECRET_KEY = os.getenv("SECRET_KEY", "changeme-in-production-please-set-secret-key")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")