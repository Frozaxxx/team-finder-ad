import re

LIST_PAGE_SIZE = 12

GITHUB_HOSTS = frozenset({"github.com", "www.github.com"})
GITHUB_URL_SCHEMES = frozenset({"http", "https"})

PHONE_MAX_LENGTH = 12
PHONE_PATTERN = re.compile(r"(?:8|\+7)(?P<number>[0-9]{10})")
