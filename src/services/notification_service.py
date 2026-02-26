from __future__ import annotations

from typing import Any

import httpx
from loguru import logger
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from src.core.config import get_settings


class NotificationService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def send_email(self, to_email: str, subject: str, content: str) -> None:
        if not self.settings.sendgrid_api_key:
            logger.info("SENDGRID_API_KEY not configured. Skipping email delivery.")
            return

        message = Mail(
            from_email=self.settings.from_email,
            to_emails=to_email,
            subject=subject,
            html_content=content,
        )
        try:
            client = SendGridAPIClient(self.settings.sendgrid_api_key)
            client.send(message)
        except Exception as exc:
            logger.error("SendGrid delivery failed: %s", exc)

    async def send_slack(self, text: str, metadata: dict[str, Any] | None = None) -> None:
        if not self.settings.slack_webhook_url:
            logger.info("SLACK_WEBHOOK_URL not configured. Skipping Slack delivery.")
            return

        payload = {"text": text}
        if metadata:
            payload["blocks"] = [
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": text},
                },
                {
                    "type": "context",
                    "elements": [
                        {
                            "type": "mrkdwn",
                            "text": " | ".join(f"*{k}*: {v}" for k, v in metadata.items()),
                        }
                    ],
                },
            ]

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(self.settings.slack_webhook_url, json=payload)
        except Exception as exc:
            logger.error("Slack delivery failed: %s", exc)
