from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="INTERACTIONCOST_", env_file=".env", extra="ignore"
    )

    demo_mode: bool = True
    model_path: Path = Path("artifacts/models/interactioncost.joblib")
    data_dir: Path = Path("data")
    allowed_origins: str = "http://localhost:3000"
    max_request_chars: int = 12_000
    max_batch_size: int = 20


settings = Settings()
