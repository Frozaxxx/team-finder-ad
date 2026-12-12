import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError


def validate_github_url(value):
    try:
        url = urlsplit(value)
    except ValueError as error:
        raise ValidationError("Введите корректную ссылку на github.com.") from error
    if (
        url.scheme not in ("http", "https")
        or url.hostname not in ("github.com", "www.github.com")
        or url.username is not None
    ):
        raise ValidationError("Введите ссылку на github.com.")


def normalize_phone(value):
    if not value:
        return None
    if not re.fullmatch(r"(?:8|\+7)[0-9]{10}", value):
        raise ValidationError("Введите телефон в формате 8XXXXXXXXXX или +7XXXXXXXXXX.")
    return f"+7{value[-10:]}"
