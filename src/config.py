"""Application configuration using Pydantic Settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for Project Jarvis."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_env: str = "development"
    log_level: str = "INFO"

    # FastAPI
    api_host: str = "0.0.0.0"
    api_port: int = 9992

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_embedding_model: str = "nomic-embed-text"

    # ChromaDB
    chroma_persist_dir: str = "./data/chroma"

    # Obsidian / Notes
    obsidian_vault_path: str = "./data/obsidian_vault"

    # GLPI (Basic auth: user + password | alternativo: app_token + user_token)
    glpi_base_url: str = ""
    glpi_user: str = ""
    glpi_password: str = ""
    glpi_app_token: str = ""
    glpi_user_token: str = ""
    glpi_ticket_filter: str = "1822"  # IDs separados por vírgula; vazio = todos

    def glpi_allowed_ticket_ids(self) -> set[str] | None:
        """IDs permitidos (filtro). None = sem filtro."""
        if not (s := (self.glpi_ticket_filter or "").strip()):
            return None
        return {x.strip() for x in s.split(",") if x.strip()}

    # Email - IMAP (leitura) e SMTP (envio)
    email_imap_host: str = ""
    email_imap_port: int = 993
    email_smtp_host: str = ""
    email_smtp_port: int = 465
    email_user: str = ""
    email_password: str = ""
    email_use_tls: bool = True  # True para porta 587, False para 465 (SSL)

    # SEI (Web automation)
    sei_base_url: str = ""
    sei_user: str = ""
    sei_password: str = ""
    sei_organization: str = ""  # Valor do select selOrgao (ex: "8" para HMMG)

    # Telegram Bot
    telegram_bot_token: str = ""
