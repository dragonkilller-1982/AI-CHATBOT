import smtplib
import ssl
from email.message import EmailMessage

from config import (
    SMTP_FROM_EMAIL,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USERNAME,
    SMTP_USE_SSL,
    SMTP_USE_TLS,
    OTP_EXPIRY_MINUTES,
)


class EmailDeliveryNotConfigured(Exception):
    pass


def send_registration_otp(email: str, otp: str):
    if not SMTP_HOST or not SMTP_FROM_EMAIL:
        raise EmailDeliveryNotConfigured(
            "Configure SMTP_HOST and SMTP_FROM_EMAIL in Backend/.env to enable email verification."
        )
    if bool(SMTP_USERNAME) != bool(SMTP_PASSWORD):
        raise EmailDeliveryNotConfigured(
            "Set both SMTP_USERNAME and SMTP_PASSWORD, or leave both empty."
        )
    if SMTP_USE_SSL and SMTP_USE_TLS:
        raise EmailDeliveryNotConfigured(
            "Use SMTP_USE_SSL or SMTP_USE_TLS, not both."
        )

    message = EmailMessage()
    message["Subject"] = "Your AI Chatbot verification code"
    message["From"] = SMTP_FROM_EMAIL
    message["To"] = email
    message.set_content(
        "Use this six-digit code to verify your email and create your account:\n\n"
        f"{otp}\n\n"
        f"This code expires in {OTP_EXPIRY_MINUTES} minutes. "
        "If you did not request it, ignore this email."
    )

    smtp_class = smtplib.SMTP_SSL if SMTP_USE_SSL else smtplib.SMTP
    with smtp_class(SMTP_HOST, SMTP_PORT, timeout=20) as server:
        if SMTP_USE_TLS:
            server.starttls(context=ssl.create_default_context())
        if SMTP_USERNAME:
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(message)
