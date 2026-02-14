from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openrouter_api_key: str = Field(default="", validation_alias="OPENROUTER_API_KEY")
    openrouter_model: str = "anthropic/claude-opus-4.6"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    database_path: str = "data/parts.db"
    projects_path: str = "data/projects"
    debug: bool = False

    model_config = {"env_prefix": "BUILDOR_", "populate_by_name": True}


settings = Settings()
