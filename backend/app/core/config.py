import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

# Load environment variables from backend/.env when present.
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


class Settings(BaseModel):
    service_name: str = "utd24-backend"
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./utd24.db")


settings = Settings()
