"""Application configuration"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # Google AI Configuration
    google_api_key: str
    google_cloud_project: str = ""
    google_application_credentials: str = ""

    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    environment: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "sqlite+aiosqlite:///./agent.db"
    redis_url: str = "redis://localhost:6379/0"

    # Model Configuration
    default_model: str = "gemini-1.5-pro"
    fallback_model: str = "gemini-1.5-flash"
    max_tokens: int = 8192
    temperature: float = 0.7

    # Security
    secret_key: str = "dev-secret-key-change-in-production"
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:3001"]

    # Code Execution
    code_execution_timeout: int = 30
    enable_code_execution: bool = True
    sandbox_mode: bool = True

    # Observability
    enable_tracing: bool = True
    enable_metrics: bool = True
    otlp_endpoint: str = "http://localhost:4317"

    # Storage
    artifact_storage_bucket: str = ""
    local_artifact_path: str = "/tmp/artifacts"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
