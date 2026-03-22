"""Email Agent - IMAP (leitura) e SMTP (envio).

Monitora caixa de entrada, filtra e-mails de trabalho, identifica urgências.
Equivalente a: curl -u "user:password" --url "imaps://imap.gmail.com:993/INBOX"
"""

import email
import imaplib
import logging
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

from src.integrations.base import BaseAgent

logger = logging.getLogger(__name__)


class EmailAgent(BaseAgent):
    """Monitora e-mail via IMAP e envia via SMTP."""

    name = "email"

    def __init__(
        self,
        imap_host: str,
        imap_port: int,
        smtp_host: str,
        smtp_port: int,
        user: str,
        password: str,
        use_tls: bool = True,
    ) -> None:
        self.imap_host = imap_host
        self.imap_port = imap_port
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.user = user
        self.password = password
        self.use_tls = use_tls
        self._imap: imaplib.IMAP4_SSL | None = None
        self._smtp: smtplib.SMTP | smtplib.SMTP_SSL | None = None

    def _normalize_password(self, p: str) -> str:
        """Remove espaços e quebras de linha da senha (comum ao copiar do .env)."""
        if not p:
            return ""
        return p.replace(" ", "").replace("\r", "").replace("\n", "").strip()

    def connect_sync(self) -> tuple[bool, str]:
        """Conecta ao IMAP de forma síncrona. Retorna (sucesso, mensagem_erro)."""
        try:
            user = (self.user or "").strip()
            pwd = self._normalize_password(self.password or "")
            if not user or not pwd:
                return False, "EMAIL_USER ou EMAIL_PASSWORD vazios no .env"
            ctx = ssl.create_default_context()
            self._imap = imaplib.IMAP4_SSL(
                self.imap_host, self.imap_port, ssl_context=ctx
            )
            self._imap.login(user, pwd)
            return True, ""
        except Exception as e:
            err = str(e)
            logger.warning("IMAP connect failed: %s", err)
            return False, err

    async def connect(self) -> bool:
        """Conecta ao servidor IMAP (imaps://host:993 como no curl)."""
        ok, _ = self.connect_sync()
        return ok

    async def disconnect(self) -> None:
        """Fecha conexões IMAP e SMTP."""
        if self._imap:
            try:
                self._imap.logout()
            except Exception:
                pass
            self._imap = None
        if self._smtp:
            try:
                self._smtp.quit()
            except Exception:
                pass
            self._smtp = None

    async def fetch_recent_mails(self, limit: int = 50) -> list[dict[str, Any]]:
        """Busca e-mails recentes da caixa de entrada."""
        if not self._imap and not await self.connect():
            return []

        result: list[dict[str, Any]] = []
        try:
            self._imap.select("INBOX")
            _, msg_ids = self._imap.search(None, "ALL")
            ids = msg_ids[0].split()
            for mid in reversed(ids[-limit:]):
                _, data = self._imap.fetch(mid, "(RFC822)")
                raw = data[0][1]
                msg = email.message_from_bytes(raw)
                subject = msg.get("Subject", "")
                from_ = msg.get("From", "")
                date_ = msg.get("Date", "")
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            body = part.get_payload(decode=True)
                            if body:
                                body = body.decode(errors="replace")
                            break
                else:
                    payload = msg.get_payload(decode=True)
                    if payload:
                        body = payload.decode(errors="replace")
                result.append({
                    "id": mid.decode() if isinstance(mid, bytes) else mid,
                    "subject": subject,
                    "from": from_,
                    "date": date_,
                    "body_preview": (body or "")[:500],
                    "is_urgent": self.is_urgent(msg),
                })
        except Exception:
            pass
        return result

    def is_urgent(self, msg: email.message.Message) -> bool:
        """Heurística para detectar e-mails urgentes."""
        subject = (msg.get("Subject") or "").upper()
        if "URGENTE" in subject or "URGENT" in subject or "PRIORIT" in subject:
            return True
        priority = msg.get("X-Priority", msg.get("Importance", ""))
        if priority in ("1", "2", "high"):
            return True
        return False

    def send_email(
        self,
        to: str | list[str],
        subject: str,
        body: str,
        body_html: str | None = None,
    ) -> bool:
        """Envia e-mail via SMTP."""
        to_list = [to] if isinstance(to, str) else to
        try:
            if self.smtp_port == 465:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(self.smtp_host, self.smtp_port, context=context) as server:
                    pwd = (self.password or "").replace(" ", "")
                    server.login(self.user, pwd or self.password)
                    msg = MIMEMultipart("alternative")
                    msg["Subject"] = subject
                    msg["From"] = self.user
                    msg["To"] = ", ".join(to_list)
                    msg.attach(MIMEText(body, "plain"))
                    if body_html:
                        msg.attach(MIMEText(body_html, "html"))
                    server.sendmail(self.user, to_list, msg.as_string())
            else:
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    if self.use_tls:
                        server.starttls(context=ssl.create_default_context())
                    pwd = (self.password or "").replace(" ", "")
                    server.login(self.user, pwd or self.password)
                    msg = MIMEMultipart("alternative")
                    msg["Subject"] = subject
                    msg["From"] = self.user
                    msg["To"] = ", ".join(to_list)
                    msg.attach(MIMEText(body, "plain"))
                    if body_html:
                        msg.attach(MIMEText(body_html, "html"))
                    server.sendmail(self.user, to_list, msg.as_string())
            return True
        except Exception:
            return False
