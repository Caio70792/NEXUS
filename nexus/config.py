import os
from pathlib import Path

from dotenv import load_dotenv

# Carrega exclusivamente o .env localizado na raiz do projeto NEXUS.
# Assim, outros arquivos .env em pastas diferentes não serão procurados.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=True)

TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
AI_PROVIDER = os.getenv("AI_PROVIDER", "groq").strip().lower()
AI_API_KEY = os.getenv("AI_API_KEY", "").strip()
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-20b").strip()
AI_BASE_URL = os.getenv(
    "AI_BASE_URL",
    "https://api.groq.com/openai/v1",
).rstrip("/")
