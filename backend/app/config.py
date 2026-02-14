from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openrouter_api_key: str = ""
    openrouter_model: str = "anthropic/claude-sonnet-4-20250514"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    database_path: str = "data/parts.db"
    projects_path: str = "data/projects"
    debug: bool = False

    model_config = {"env_prefix": "BUILDOR_"}


settings = Settings()
