"""Runtime configuration for the hub agent.

Settings load from environment variables (prefix ``HUB_``) or a local ``.env`` file.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HUB_", env_file=".env", extra="ignore")

    # Where SQLite (or, later, Postgres) lives. UUID PKs keep local->server sync clean.
    db_url: str = "sqlite:///hub.db"

    # Auth seam: a fixed token for the local agent today; real validation arrives with multi-user.
    agent_token: str = "local-dev"

    # Origins allowed to call the API. The Vite dev server by default.
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Default to simulated transports so the whole app is demoable with no hardware attached.
    simulate_hardware: bool = True

    host: str = "127.0.0.1"
    port: int = 8000


settings = Settings()
