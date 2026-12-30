from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App
    app_name: str = "ResearchPilot AI"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # Security
    secret_key: str = "dev-only-insecure-secret-change-in-production-min-32-chars"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    reset_token_expire_minutes: int = 30
    cors_origins: str = "http://localhost:5174,http://127.0.0.1:5174"

    # Database
    database_url: str = "sqlite:///./researchpilot.db"

    # Uploads
    upload_dir: str = "./uploads"
    max_upload_mb: int = 25

    # Rate limit
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60

    # Academic APIs
    academic_contact_email: Optional[str] = None
    academic_request_timeout_seconds: int = 20
    openalex_api_key: Optional[str] = None
    semantic_scholar_api_key: Optional[str] = None

    # LLM Config
    llm_provider: str = "gemini"
    llm_fallback_order: str = "gemini,groq,openrouter"
    llm_model: Optional[str] = None
    llm_model_summary: Optional[str] = None
    llm_model_gap: Optional[str] = None
    llm_model_review: Optional[str] = None
    llm_timeout_seconds: int = 60
    llm_max_retries: int = 2
    monthly_api_budget_usd: float = 0.0

    gemini_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    embedding_provider: str = "auto"

    @field_validator("cors_origins")
    @classmethod
    def normalize_origins(cls, value: str) -> str:
        return value.strip()

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    def get_configured_llm_providers(self) -> List[str]:
        """Return configured LLM providers honoring preferred provider & fallback order (never exposes keys)."""
        key_map = {
            "gemini": bool(self.gemini_api_key),
            "groq": bool(self.groq_api_key),
            "openrouter": bool(self.openrouter_api_key),
        }
        ordered: List[str] = []
        preferred = (self.llm_provider or "").strip().lower()
        if preferred in key_map and key_map[preferred]:
            ordered.append(preferred)
        for p in (self.llm_fallback_order or "").split(","):
            name = p.strip().lower()
            if name in key_map and key_map[name] and name not in ordered:
                ordered.append(name)
        for name, present in key_map.items():
            if present and name not in ordered:
                ordered.append(name)
        return ordered

    def get_active_llm_provider(self) -> Optional[str]:
        providers = self.get_configured_llm_providers()
        return providers[0] if providers else None

    def is_llm_configured(self) -> bool:
        return bool(self.get_configured_llm_providers())

    def get_model_for_provider(self, provider: str, task: str = "default") -> Optional[str]:
        if provider == "gemini":
            if task == "summary" and self.llm_model_summary:
                return self.llm_model_summary
            if task == "gap" and self.llm_model_gap:
                return self.llm_model_gap
            if task == "review" and self.llm_model_review:
                return self.llm_model_review
            return self.llm_model or "gemini-2.5-flash"
        return None

    def get_credential_presence(self) -> dict:
        """Boolean presence map only — never returns any secret values."""
        return {
            "gemini_api_key": bool(self.gemini_api_key),
            "groq_api_key": bool(self.groq_api_key),
            "openrouter_api_key": bool(self.openrouter_api_key),
            "openalex_api_key": bool(self.openalex_api_key),
            "semantic_scholar_api_key": bool(self.semantic_scholar_api_key),
            "academic_contact_email": bool(self.academic_contact_email),
            "strong_secret_key": len(self.secret_key or "") >= 32 and not (self.secret_key or "").startswith(("dev-only-", "change-me-")),
        }

    def validate_production_security(self) -> None:
        if self.app_env.lower() == "production":
            if len(self.secret_key or "") < 32 or (self.secret_key or "").startswith(("dev-only-", "change-me-")):
                raise RuntimeError(
                    "Refusing to start in production with a default or weak SECRET_KEY. "
                    "Set a random 32+ character SECRET_KEY environment variable."
                )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
