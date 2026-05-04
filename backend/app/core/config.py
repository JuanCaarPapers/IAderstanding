from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "postgresql+asyncpg://ianderstanding:change_me_in_production@db:5432/ianderstanding_db"
    SECRET_KEY: str = "change_me"
    JWT_EXPIRE_MINUTES: int = 60

    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/auth/google/callback"

    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    GOOGLE_API_KEY: str = ""          # Gemini generative AI — distinto de GOOGLE_CLIENT_ID (OAuth)
    LLM_PROVIDER: str = "anthropic"   # "anthropic" | "openai" | "google"

    APP_ENV: str = "development"
    APP_VERSION: str = "0.1.0"


settings = Settings()
