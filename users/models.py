from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models

from team_finder.constants import PHONE_MAX_LENGTH
from team_finder.validators import normalize_phone, validate_github_url
from users.avatars import initials_avatar
from users.constants import ABOUT_MAX_LENGTH, SKILL_NAME_MAX_LENGTH, USER_NAME_MAX_LENGTH


class UserManager(BaseUserManager):
    use_in_migrations = True

    @classmethod
    def normalize_email(cls, email):
        return super().normalize_email(email).lower()

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Укажите адрес электронной почты.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:
            raise ValueError("Суперпользователь должен иметь доступ к админке и все права.")
        return self.create_user(email, password, **extra_fields)


class SkillManager(models.Manager):
    def resolve_name(self, name):
        skill = self.filter(name__iexact=name).first()
        if skill is not None:
            return skill
        skill, _ = self.get_or_create(name=name)
        return skill


class Skill(models.Model):
    name = models.CharField("Название", max_length=SKILL_NAME_MAX_LENGTH, unique=True)
    objects = SkillManager()

    class Meta:
        ordering = ("name",)
        verbose_name = "навык"
        verbose_name_plural = "навыки"

    def __str__(self):
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Имейл", unique=True)
    name = models.CharField("Имя", max_length=USER_NAME_MAX_LENGTH)
    surname = models.CharField("Фамилия", max_length=USER_NAME_MAX_LENGTH)
    avatar = models.ImageField("Аватар", upload_to="avatars/", blank=True)
    phone = models.CharField(
        "Телефон", max_length=PHONE_MAX_LENGTH, blank=True, null=True, unique=True,
    )
    github_url = models.URLField("Ссылка на GitHub", blank=True, validators=[validate_github_url])
    about = models.TextField("О себе", max_length=ABOUT_MAX_LENGTH, blank=True)
    is_active = models.BooleanField("Активный", default=True)
    is_staff = models.BooleanField("Доступ к админке", default=False)
    date_joined = models.DateTimeField("Дата регистрации", auto_now_add=True)
    favorites = models.ManyToManyField(
        "projects.Project", related_name="interested_users", blank=True,
        verbose_name="Избранное",
    )
    skills = models.ManyToManyField(Skill, related_name="users", blank=True, verbose_name="Навыки")

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]
    objects = UserManager()

    class Meta:
        ordering = ("-date_joined", "email")
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def clean(self):
        super().clean()
        self.email = UserManager.normalize_email(self.email)
        try:
            self.phone = normalize_phone(self.phone)
        except ValidationError as error:
            raise ValidationError({"phone": error}) from error

    def save(self, *args, **kwargs):
        self.email = UserManager.normalize_email(self.email)
        self.phone = normalize_phone(self.phone)
        if self._state.adding and not self.avatar:
            self.avatar = initials_avatar(self.name, self.email)
        super().save(*args, **kwargs)

    def get_full_name(self):
        return f"{self.name} {self.surname}"

    def get_short_name(self):
        return self.name
