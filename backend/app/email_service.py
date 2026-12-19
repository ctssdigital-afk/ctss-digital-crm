import html
import logging
import smtplib
from email.message import EmailMessage

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


def send_confirmation_email(recipient: str, customer_name: str) -> None:
    settings = get_settings()
    if not settings.smtp_host or not settings.smtp_from_address:
        logger.error("Confirmation email not sent: SMTP_HOST and SMTP_FROM_ADDRESS are required")
        return

    name = html.escape(customer_name)
    message = EmailMessage()
    message["Subject"] = "We received your service request"
    message["From"] = settings.smtp_from_address
    message["To"] = recipient
    message.set_content(
        f"Hello {customer_name},\n\nYour request for service has been received. "
        "A representative will reach out to you during business hours."
    )
    message.add_alternative(
        "<!doctype html><html><body>"
        f"<p>Hello {name},</p>"
        "<p>Your request for service has been received. "
        "A representative will reach out to you during business hours.</p>"
        "<p>Thank you,<br>Chinni Lawn &amp; Sprinkler Services</p>"
        "</body></html>",
        subtype="html",
    )

    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
                _send(smtp, settings, message)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
                smtp.starttls()
                _send(smtp, settings, message)
    except (OSError, smtplib.SMTPException):
        logger.exception("Failed to send confirmation email to %s", recipient)


def _send(smtp: smtplib.SMTP, settings: Settings, message: EmailMessage) -> None:
    if settings.smtp_username:
        smtp.login(settings.smtp_username, settings.smtp_password)
    smtp.send_message(message)
