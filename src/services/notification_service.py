from __future__ import annotations

from email.message import EmailMessage
import smtplib
from typing import Any

import httpx
from loguru import logger

from src.core.config import get_settings


class NotificationService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def send_email(self, to_email: str, subject: str, content: str) -> None:
        if not self.settings.smtp_host:
            logger.info("SMTP_HOST not configured. Skipping email delivery.")
            return

        message = EmailMessage()
        message["From"] = self.settings.from_email
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(content)

        try:
            with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=20) as smtp:
                if self.settings.smtp_use_tls:
                    smtp.starttls()
                if self.settings.smtp_username and self.settings.smtp_password:
                    smtp.login(self.settings.smtp_username, self.settings.smtp_password)
                smtp.send_message(message)
        except Exception as exc:
            logger.error("SMTP delivery failed: %s", exc)

    async def send_webhook(self, text: str, metadata: dict[str, Any] | None = None) -> None:
        if not self.settings.notification_webhook_url:
            logger.info("NOTIFICATION_WEBHOOK_URL not configured. Skipping webhook delivery.")
            return

        payload: dict[str, Any] = {"text": text}
        if metadata:
            payload["metadata"] = metadata

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(self.settings.notification_webhook_url, json=payload)
        except Exception as exc:
            logger.error("Webhook delivery failed: %s", exc)
