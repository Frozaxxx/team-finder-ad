from django.conf import settings
from django.db import models

from team_finder.validators import validate_github_url

from .constants import (
    PROJECT_NAME_MAX_LENGTH, PROJECT_ORDERING, PROJECT_STATUS_MAX_LENGTH, ProjectStatus,
)


class ProjectQuerySet(models.QuerySet):
    def with_participant_count(self):
        return self.annotate(participant_count=models.Count("participants")).order_by(
            *PROJECT_ORDERING,
        )


class Project(models.Model):
    Status = ProjectStatus

    name = models.CharField("Название проекта", max_length=PROJECT_NAME_MAX_LENGTH)
    description = models.TextField("Описание проекта", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_projects",
        verbose_name="Автор",
    )
    created_at = models.DateTimeField("Дата публикации", auto_now_add=True)
    github_url = models.URLField("Ссылка на GitHub", blank=True, validators=[validate_github_url])
    status = models.CharField(
        "Статус", max_length=PROJECT_STATUS_MAX_LENGTH,
        choices=ProjectStatus, default=ProjectStatus.OPEN,
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="participated_projects", blank=True,
        verbose_name="Участники",
    )
    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering = PROJECT_ORDERING
        indexes = [models.Index(fields=["-created_at", "-id"], name="project_newest_idx")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=ProjectStatus.values), name="project_valid_status",
            ),
        ]
        verbose_name = "проект"
        verbose_name_plural = "проекты"

    def __str__(self):
        return self.name
