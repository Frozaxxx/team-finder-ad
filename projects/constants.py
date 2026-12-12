from django.db import models

PROJECT_NAME_MAX_LENGTH = 200


class ProjectStatus(models.TextChoices):
    OPEN = "open", "Открыт"
    CLOSED = "closed", "Закрыт"
