from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/.env, independentemente da pasta de onde o processo foi iniciado.
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8")

    database_url: str = "postgresql+psycopg://jogos:jogos@localhost:5432/jogos"
    secret_key: str  # sem valor padrão de propósito: a API não sobe sem ela
    cookie_secure: bool = False  # True em produção (HTTPS)


settings = Settings()
