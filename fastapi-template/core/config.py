from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "fastapi-template"
    debug: bool = True
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    database_url: str = "postgresql://postgres:postgres@localhost:5432/fastapi_template"
    log_level: str = "DEBUG"

    model_config = {"env_prefix": "", "case_sensitive": False}


settings = Settings(_env_file=".env", _env_file_encoding="utf-8")
