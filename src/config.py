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

    # GLPI
    glpi_base_url: str = ""
    glpi_app_token: str = ""
    glpi_user_token: str = ""

    # Email
    email_imap_host: str = ""
    email_imap_port: int = 993
    email_user: str = ""
    email_password: str = ""

    # SEI
    sei_base_url: str = ""
    sei_user: str = ""
    sei_password: str = ""

    # WhatsApp
    whatsapp_webhook_verify_token: str = ""
    whatsapp_access_token: str = ""
