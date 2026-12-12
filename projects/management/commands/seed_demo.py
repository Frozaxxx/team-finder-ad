from django.core.management.base import BaseCommand
from django.db import transaction

from projects.models import Project
from users.models import Skill, User

DEMO_ACCOUNTS = (
    ("maria", "Мария", "Волкова", "Карта волонтёрских событий",
     "Календарь волонтёрских мероприятий и карта площадок для помощи.", "Django"),
    ("pavel", "Павел", "Лебедев", "Мастерская открытых данных",
     "Подборка городских данных и инструменты для их визуализации.", "Python"),
    ("elena", "Елена", "Орлова", "Клуб обмена книгами",
     "Помогаем соседям обмениваться книгами и находить новые издания.", "Figma"),
)


class Command(BaseCommand):
    help = "Создаёт три демо-аккаунта и проекты для проверки TeamFinder."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Пароль для новых демо-аккаунтов.")

    @transaction.atomic
    def handle(self, *args, **options):
        accounts = []
        projects = []
        for login, name, surname, title, description, skill_name in DEMO_ACCOUNTS:
            email = f"{login}@teamfinder.test"
            account = User.objects.filter(email=email).first()
            if account is None:
                account = User.objects.create_user(
                    email, options["password"], name=name, surname=surname,
                )
            project, _ = Project.objects.get_or_create(
                owner=account, name=title, defaults={"description": description},
            )
            skill, _ = Skill.objects.get_or_create(
                name__iexact=skill_name, defaults={"name": skill_name},
            )
            account.skills.add(skill)
            project.participants.add(account)
            accounts.append(account)
            projects.append(project)
            self.stdout.write(f"{email} — {title}")

        maria, pavel, elena = accounts
        maria_project, pavel_project, elena_project = projects
        maria.favorites.add(pavel_project)
        elena.favorites.add(maria_project)
        maria_project.participants.add(pavel)
        elena_project.participants.add(maria)
