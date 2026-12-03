"""
Відправка листа з підтвердженням email.

Усі SMTP-дані (сервер, порт, логін, пароль, відправник) беруться
ТІЛЬКИ зі змінних середовища (або з файлу .env, який не потрапляє в git).
У коді жодних паролів немає.

Потрібні змінні середовища (див. .env.example):
    SMTP_HOST       - адреса SMTP-сервера, напр. smtp.gmail.com
    SMTP_PORT       - порт (587 для STARTTLS, 465 для SSL)
    SMTP_USER       - логін
    SMTP_PASSWORD   - пароль (для Gmail - пароль застосунку)
    SMTP_SENDER     - адреса відправника (необов'язково, за замовчуванням = SMTP_USER)
    SMTP_USE_SSL    - "true", якщо порт 465 (необов'язково, за замовчуванням false)
"""

import os
import smtplib
import ssl
from email.message import EmailMessage

from jinja2 import Environment, FileSystemLoader, select_autoescape

try:
    # Якщо встановлено python-dotenv - підтягуємо змінні з файлу .env
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates", "emails")

_jinja_env = Environment(
    loader = FileSystemLoader(TEMPLATES_DIR),
    autoescape = select_autoescape(["html"]),
)


def _get_smtp_settings() -> dict:
    """Зчитує налаштування SMTP зі змінних середовища."""
    host = os.getenv("SMTP_HOST")
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")

    missing = [
        name for name, value in (
            ("SMTP_HOST", host),
            ("SMTP_USER", user),
            ("SMTP_PASSWORD", password),
        ) if not value
    ]
    if missing:
        raise RuntimeError(
            f"Не задані змінні середовища для SMTP: {', '.join(missing)}"
        )

    return {
        "host": host,
        "port": int(os.getenv("SMTP_PORT", "587")),
        "user": user,
        "password": password,
        "sender": os.getenv("SMTP_SENDER") or user,
        "use_ssl": os.getenv("SMTP_USE_SSL", "false").lower() in ("1", "true", "yes"),
    }


def send_confirmation_email(recipient_email: str, confirmation_link: str) -> None:
    """
    Відправляє лист з кнопкою підтвердження.

    :param recipient_email: email отримувача
    :param confirmation_link: посилання, на яке веде кнопка в листі
    :raises RuntimeError: якщо не задані SMTP-налаштування
    :raises smtplib.SMTPException: якщо лист не вдалося відправити
    """
    settings = _get_smtp_settings()

    message = EmailMessage()
    message["Subject"] = "Підтвердження email"
    message["From"] = settings["sender"]
    message["To"] = recipient_email

    # Текстова версія - для поштових клієнтів, які не показують HTML
    message.set_content(
        "Вітаємо!\n\n"
        "Щоб підтвердити свою пошту, перейдіть за посиланням:\n"
        f"{confirmation_link}\n\n"
        "Якщо ви не реєструвалися, просто проігноруйте цей лист."
    )

    # HTML-версія з кнопкою
    html = _jinja_env.get_template("confirm_email.html").render(
        confirmation_link = confirmation_link,
    )
    message.add_alternative(html, subtype = "html")

    context = ssl.create_default_context()

    if settings["use_ssl"]:
        with smtplib.SMTP_SSL(settings["host"], settings["port"], context = context) as server:
            server.login(settings["user"], settings["password"])
            server.send_message(message)
    else:
        with smtplib.SMTP(settings["host"], settings["port"]) as server:
            server.starttls(context = context)
            server.login(settings["user"], settings["password"])
            server.send_message(message)
