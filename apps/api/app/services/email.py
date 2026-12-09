"""E-mail delivery for account notifications.

The app never sends a token from memory to a logging backend.  Messages are
built here, handed to a sender, and only the sender's success/failure is
logged by the caller.  ``EMAIL_MODE=console_file`` is a development-only
outbox: it writes message bodies (including links/tokens) to a private JSONL
file.  It is not a delivery guarantee and must not be used in production.

Production uses SMTP (``EMAIL_MODE=smtp``) with credentials supplied only by
the environment.  ``EMAIL_MODE=none`` is explicit and makes
registration/password reset fail with 503 rather than implying delivery.
"""
from __future__ import annotations

import html
import json
import logging
import os
import smtplib
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol
from urllib.parse import quote

from app.core.config import settings


class EmailDeliveryError(Exception):
    """Raised when an e-mail cannot be sent safely."""


@dataclass(frozen=True)
class OutgoingEmail:
    to_email: str
    subject: str
    text: str
    html: str
    template: str


class EmailSender(Protocol):
    def send(self, message: OutgoingEmail) -> None: ...


class NullEmailSender:
    def send(self, message: OutgoingEmail) -> None:  # noqa: ARG002
        raise EmailDeliveryError("email delivery is not configured")


class ConsoleFileEmailSender:
    """Development outbox.  Local use only; the file contains live links."""

    def __init__(self, path: str) -> None:
        self.path = Path(path)

    def send(self, message: OutgoingEmail) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "to": message.to_email,
                "subject": message.subject,
                "text": message.text,
                "html": message.html,
                "template": message.template,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT
            fd = os.open(self.path, flags, 0o600)
            try:
                os.write(fd, (json.dumps(payload, ensure_ascii=False) + "\n").encode())
            finally:
                os.close(fd)
        except OSError as exc:
            raise EmailDeliveryError("unable to write e-mail outbox") from exc


class SmtpEmailSender:
    def __init__(self) -> None:
        self.host = settings.smtp_host
        self.port = settings.smtp_port
        self.username = settings.smtp_username
        self.password = settings.smtp_password
        self.use_ssl = settings.smtp_ssl
        self.use_starttls = settings.smtp_starttls and not settings.smtp_ssl
        self.sender = settings.email_from

    def send(self, message: OutgoingEmail) -> None:
        if not self.host:
            raise EmailDeliveryError("SMTP_HOST is not configured")

        email = EmailMessage()
        email["From"] = self.sender
        email["To"] = message.to_email
        email["Subject"] = message.subject
        email.set_content(message.text)
        email.add_alternative(message.html, subtype="html")

        try:
            if self.use_ssl:
                context = ssl.create_default_context()
                client: smtplib.SMTP | smtplib.SMTP_SSL = smtplib.SMTP_SSL(
                    self.host, self.port, timeout=10, context=context
                )
            else:
                client = smtplib.SMTP(self.host, self.port, timeout=10)
            with client:
                if self.use_starttls and not self.use_ssl:
                    client.starttls(context=ssl.create_default_context())
                if self.username:
                    client.login(self.username, self.password)
                client.sendmail(self.sender, [message.to_email], email.as_string())
        except (OSError, smtplib.SMTPException) as exc:
            # Do not include credentials or message content in the exception.
            raise EmailDeliveryError("unable to send e-mail") from exc


def _verification_message(to_email: str, token: str) -> OutgoingEmail:
    link = f"{settings.app_public_url}/verify-email?token={quote(token, safe='')}"
    text = (
        "Welcome to FORMNEXA.\n\n"
        "Verify your e-mail address to activate your account:\n\n"
        f"{link}\n\n"
        "This link expires. If you did not create an account, ignore this message.\n"
    )
    html_text = (
        "<div style=\"font-family:system-ui,-apple-system,Segoe UI,sans-serif;"
        "max-width:560px;margin:0 auto;color:#17212b\">"
        "<h1 style=\"font-size:22px\">Welcome to FORMNEXA</h1>"
        "<p>Verify your e-mail address to activate your account:</p>"
        f"<p><a href=\"{html.escape(link, quote=True)}\" "
        "style=\"display:inline-block;padding:12px 18px;background:#2f6feb;"
        "color:#fff;border-radius:8px;text-decoration:none\">Verify e-mail</a></p>"
        "<p style=\"color:#5b6570;font-size:13px\">"
        "This link expires. If you did not create an account, ignore this message.</p>"
        "</div>"
    )
    return OutgoingEmail(
        to_email=to_email,
        subject="Verify your FORMNEXA e-mail",
        text=text,
        html=html_text,
        template="email_verification",
    )


def _reset_message(to_email: str, token: str) -> OutgoingEmail:
    link = f"{settings.app_public_url}/reset-password?token={quote(token, safe='')}"
    text = (
        "A password reset was requested for your FORMNEXA account.\n\n"
        "Choose a new password:\n\n"
        f"{link}\n\n"
        "This link expires and can be used once. "
        "If you did not request this, ignore this message and consider "
        "changing your password if you suspect access.\n"
    )
    html_text = (
        "<div style=\"font-family:system-ui,-apple-system,Segoe UI,sans-serif;"
        "max-width:560px;margin:0 auto;color:#17212b\">"
        "<h1 style=\"font-size:22px\">Reset your FORMNEXA password</h1>"
        "<p>Choose a new password:</p>"
        f"<p><a href=\"{html.escape(link, quote=True)}\" "
        "style=\"display:inline-block;padding:12px 18px;background:#2f6feb;"
        "color:#fff;border-radius:8px;text-decoration:none\">Choose new password</a></p>"
        "<p style=\"color:#5b6570;font-size:13px\">"
        "This link expires and can be used once. "
        "If you did not request this, ignore this message.</p>"
        "</div>"
    )
    return OutgoingEmail(
        to_email=to_email,
        subject="Reset your FORMNEXA password",
        text=text,
        html=html_text,
        template="password_reset",
    )


def build_verification_email(to_email: str, token: str) -> OutgoingEmail:
    return _verification_message(to_email, token)


def build_reset_email(to_email: str, token: str) -> OutgoingEmail:
    return _reset_message(to_email, token)


def get_email_sender() -> EmailSender:
    mode = settings.email_mode
    if mode == "smtp":
        return SmtpEmailSender()
    if mode == "console_file":
        return ConsoleFileEmailSender(settings.email_outbox_path)
    if mode == "none":
        if settings.app_env in {"production", "staging"}:
            logging.getLogger(__name__).error(
                "EMAIL_MODE=none in %s: email verification and password reset "
                "will return HTTP 503 instead of pretending delivery succeeded.",
                settings.app_env,
            )
        return NullEmailSender()
    # The settings validator prevents any other value, but fail closed here
    # rather than silently falling back to a sender.
    raise RuntimeError(f"Unsupported EMAIL_MODE: {mode}")