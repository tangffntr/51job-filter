from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    server_port: int = 8000
    data_dir: str = "./data"
    db_url: str = "sqlite:///./data/users.db"
    secret_key: str = "change-me-in-production"
    web_username: str = "admin"
    web_password: str = "admin123"
    token_expire_days: int = 7
    cors_origins: list[str] = ["*"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
