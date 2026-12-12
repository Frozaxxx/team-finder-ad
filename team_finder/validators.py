from urllib.parse import urlsplit

from django.core.exceptions import ValidationError

from .constants import GITHUB_HOSTS, GITHUB_URL_SCHEMES, PHONE_PATTERN


def validate_github_url(value):
    try:
        url = urlsplit(value)
    except ValueError as error:
        raise ValidationError("Введите корректную ссылку на github.com.") from error
    if (
        url.scheme not in GITHUB_URL_SCHEMES
        or url.hostname not in GITHUB_HOSTS
        or url.username is not None
    ):
        raise ValidationError("Введите ссылку на github.com.")


def normalize_phone(value):
    if not value:
        return None
    match = PHONE_PATTERN.fullmatch(value)
    if match is None:
        raise ValidationError("Введите телефон в формате 8XXXXXXXXXX или +7XXXXXXXXXX.")
    return f"+7{match['number']}"
