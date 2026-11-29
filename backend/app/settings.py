from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Samruddhi AI API"
    app_env: str = "development"
    frontend_origins: list[str] = ["http://localhost:5173"]
    log_level: str = "INFO"
    tavily_api_key: str | None = None
    youtube_api_key: str | None = None
    openalex_api_key: str | None = None
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    search_timeout_seconds: float = 8.0
    model_config = SettingsConfigDict(env_file=(".env", "backend/.env"), env_file_encoding="utf-8", extra="ignore", case_sensitive=False)

settings = Settings()
