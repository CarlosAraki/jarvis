"""Status endpoints for monitoring all resources."""

from pathlib import Path
from typing import Any

from fastapi import APIRouter

from src.config import Settings

router = APIRouter()
settings = Settings()


def _check_glpi() -> dict[str, Any]:
    """Verifica conectividade com GLPI API (Basic auth ou app/user token)."""
    if not settings.glpi_base_url:
        return {"status": "down", "message": "Não configurado"}
    use_basic = bool(settings.glpi_user and settings.glpi_password)
    use_token = bool(settings.glpi_app_token and settings.glpi_user_token)
    if not use_basic and not use_token:
        return {"status": "down", "message": "GLPI_USER/GLPI_PASSWORD ou APP/USER_TOKEN ausentes"}
    try:
        import base64

        import httpx

        url = f"{settings.glpi_base_url.rstrip('/')}/initSession/"
        headers = {"Content-Type": "application/json"}
        if use_basic:
            creds = base64.b64encode(f"{settings.glpi_user}:{settings.glpi_password}".encode()).decode()
            headers["Authorization"] = f"Basic {creds}"
        else:
            headers["Authorization"] = f"user_token {settings.glpi_user_token}"
            headers["App-Token"] = settings.glpi_app_token
        with httpx.Client(timeout=10.0) as client:
            r = client.get(url, headers=headers)
            r.raise_for_status()
            data = r.json()
        token = data.get("session_token")
        return {"status": "up", "message": "Conectado"} if token else {"status": "down", "message": "Sem token"}
    except Exception as e:
        return {"status": "down", "message": str(e)[:80]}


def _check_sei() -> dict[str, Any]:
    """Verifica se o SEI está acessível (GET na URL de login)."""
    if not settings.sei_base_url:
        return {"status": "down", "message": "Não configurado"}
    try:
        import httpx

        with httpx.Client(timeout=10.0) as client:
            r = client.get(settings.sei_base_url)
        return {"status": "up", "message": "Acessível"} if r.status_code == 200 else {"status": "down", "message": f"HTTP {r.status_code}"}
    except Exception as e:
        return {"status": "down", "message": str(e)[:80]}


def _check_email() -> dict[str, Any]:
    """Verifica conectividade IMAP."""
    if not settings.email_imap_host or not settings.email_user:
        return {"status": "down", "message": "Não configurado"}
    try:
        import ssl

        import imaplib

        ctx = ssl.create_default_context()
        conn = imaplib.IMAP4_SSL(
            settings.email_imap_host,
            settings.email_imap_port,
            ssl_context=ctx,
        )
        pwd = (settings.email_password or "").replace(" ", "")
        conn.login(settings.email_user, pwd or settings.email_password)
        conn.logout()
        return {"status": "up", "message": "Conectado"}
    except Exception as e:
        return {"status": "down", "message": str(e)[:80]}


def _check_obsidian() -> dict[str, Any]:
    """Verifica se o vault do Obsidian existe e tem arquivos .md."""
    path = Path(settings.obsidian_vault_path).expanduser().resolve()
    if not path.exists():
        return {"status": "down", "message": "Diretório não existe"}
    if not path.is_dir():
        return {"status": "down", "message": "Não é um diretório"}
    try:
        count = sum(1 for _ in path.rglob("*.md") if not any(p.startswith(".") for p in _.relative_to(path).parts))
        return {"status": "up", "message": f"{count} notas", "notes": count}
    except Exception as e:
        return {"status": "down", "message": str(e)[:80]}


def _check_redis() -> dict[str, Any]:
    """Check Redis connectivity."""
    try:
        import redis

        r = redis.from_url(settings.redis_url)
        r.ping()
        return {"status": "up", "message": "Connected"}
    except Exception as e:
        return {"status": "down", "message": str(e)}


def _check_ollama() -> dict[str, Any]:
    """Check Ollama (LLM) availability."""
    try:
        import httpx

        with httpx.Client(timeout=5.0) as client:
            r = client.get(f"{settings.ollama_base_url}/api/version")
            r.raise_for_status()
            data = r.json()
        return {"status": "up", "message": "Connected", "version": data.get("version", "?")}
    except Exception as e:
        return {"status": "down", "message": str(e)}


def _check_chromadb() -> dict[str, Any]:
    """Check ChromaDB availability."""
    try:
        from src.infrastructure.vector_store import _client

        collections = _client.list_collections()
        return {
            "status": "up",
            "message": "Connected",
            "collections": len(collections),
        }
    except Exception as e:
        return {"status": "down", "message": str(e)}


@router.get("")
def get_all_status() -> dict[str, Any]:
    """Retorna status de todos os recursos do Jarvis."""
    return {
        "api": {"status": "up", "message": "Operacional"},
        "redis": _check_redis(),
        "ollama": _check_ollama(),
        "chromadb": _check_chromadb(),
        "glpi": _check_glpi(),
        "sei": _check_sei(),
        "email": _check_email(),
        "obsidian": _check_obsidian(),
    }
