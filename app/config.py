from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    database_url: str = "mysql+pymysql://root:password@127.0.0.1:3306/invoice_db"
    invoice_storage_dir: str = str(BASE_DIR / "storage" / "generated")
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
Path(settings.invoice_storage_dir).mkdir(parents=True, exist_ok=True)
