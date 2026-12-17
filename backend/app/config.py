from pydantic_settings import BaseSettings, SettingsConfigDict


# pull keys and paths from backend/.env
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    openai_api_key: str = ""
    tavily_api_key: str = ""
    use_mock_llm: bool = False
    chroma_path: str = "./data/chroma"
    # claude model; override with ANTHROPIC_MODEL in .env
    anthropic_model: str = "claude-sonnet-4-6"


settings = Settings()
