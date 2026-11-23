"""
AmanLink Engine - Configuration
Loads settings from environment variables.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from pathlib import Path
from contextvars import ContextVar


class Settings(BaseSettings):
    # Server
    engine_host: str = "127.0.0.1"
    engine_port: int = 8000

    # External API Keys
    virustotal_api_key: str = ""
    safe_browsing_api_key: str = ""
    gemini_api_key: str = ""
    hibp_api_key: str = ""
    cloudflare_workers_ai_credential: str = ""

    # Security
    engine_api_secret: str = "changeme-amanlink-secret"

    class Config:
        env_file = Path(__file__).resolve().parent / ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


provider_overrides: ContextVar[dict[str, str]] = ContextVar('provider_overrides', default={})


class ProviderSettings:
    """Per-request credentials; never mutate shared settings between users."""
    def __getattr__(self, name):
        return provider_overrides.get().get(name, getattr(get_settings(), name))


provider_settings = ProviderSettings()
