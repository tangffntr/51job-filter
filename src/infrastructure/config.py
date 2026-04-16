from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    server_port: int = 8000
    db_url: str = "sqlite:///./data/jobfilter.db"
    web_username: str = "admin"
    web_password: str = "admin123"
    cors_origins: list[str] = ["*"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
