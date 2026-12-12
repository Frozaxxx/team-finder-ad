from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from projects.models import Project
from users.models import Skill, User

TEST_STORAGE = {
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
PASSWORD = "TeamFinder!Example2026"


@override_settings(STORAGES=TEST_STORAGE)
class TeamFinderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            "owner@example.test", PASSWORD, name="Алина", surname="Ягода",
        )
        cls.member = User.objects.create_user(
            "member@example.test", PASSWORD, name="Борис", surname="Орлов",
        )
        cls.project = Project.objects.create(name="Карта", owner=cls.owner)
        cls.project.participants.add(cls.owner)
        cls.other_project = Project.objects.create(name="Книжный клуб", owner=cls.member)
        cls.other_project.participants.add(cls.member)

    def test_registration_login_and_logout(self):
        register = reverse("users:register")
        login = reverse("users:login")
        account = {
            "name": "Мария", "surname": "Иванова", "email": "NEW@example.test",
            "password": PASSWORD,
        }
        self.assertContains(self.client.get(register), 'name="password"')
        self.assertRedirects(self.client.post(register, account), login)
        new_user = User.objects.get(email="new@example.test")
        self.assertTrue(new_user.check_password(PASSWORD))
        with new_user.avatar.open("rb") as avatar:
            self.assertEqual(Image.open(avatar).size, (192, 192))
        self.assertIn("email", self.client.post(register, account).context["form"].errors)
        self.assertRedirects(
            self.client.post(login, {"email": account["email"], "password": PASSWORD}),
            reverse("projects:list"),
        )
        self.assertRedirects(self.client.post(reverse("users:logout")), reverse("projects:list"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_saves_contacts_avatar_and_skills_after_post(self):
        self.client.force_login(self.owner)
        edit = reverse("users:edit-profile")
        original_avatar = self.owner.avatar.name
        profile = reverse("users:detail", args=[self.owner.pk])
        self.assertFalse(self.client.get(edit).context["form"].is_bound)
        with self.member.avatar.open("rb") as avatar:
            image = SimpleUploadedFile("avatar.png", avatar.read(), content_type="image/png")
        form_data = {
            "name": "Алёна", "surname": self.owner.surname, "email": self.owner.email,
            "about": "Описание", "phone": "89991112233", "github_url": "https://github.com/alena",
            "skill_names": "Python, Django, python", "avatar": image,
        }
        self.assertRedirects(self.client.post(edit, form_data), profile)
        self.owner.refresh_from_db()
        self.assertNotEqual(self.owner.avatar.name, original_avatar)
        self.assertEqual(self.owner.phone, "+79991112233")
        self.assertEqual(
            list(self.owner.skills.values_list("name", flat=True)), ["Django", "Python"],
        )
        self.assertContains(self.client.get(profile), "Алёна")
        form_data.pop("avatar")
        form_data["skill_names"] = "Django"
        self.assertRedirects(self.client.post(edit, form_data), profile)
        self.assertEqual(list(self.owner.skills.values_list("name", flat=True)), ["Django"])

    def test_existing_skill_name_is_reused_in_profile(self):
        skill = Skill.objects.create(name="Python")
        self.client.force_login(self.owner)
        profile = reverse("users:detail", kwargs={"user_id": self.owner.pk})
        response = self.client.post(reverse("users:edit-profile"), {
            "name": self.owner.name, "surname": self.owner.surname,
            "email": self.owner.email, "skill_names": "python",
        })
        self.assertRedirects(response, profile)
        self.assertEqual(list(self.owner.skills.all()), [skill])
        self.assertEqual(Skill.objects.count(), 1)

    def test_profile_rejects_duplicate_phone_and_non_github_link(self):
        self.owner.phone = "89991112233"
        self.owner.save(update_fields=["phone"])
        self.client.force_login(self.member)
        response = self.client.post(reverse("users:edit-profile"), {
            "name": self.member.name, "surname": self.member.surname,
            "email": self.member.email, "phone": "+79991112233",
            "github_url": "https://github.com.example.org/user",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("phone", response.context["form"].errors)
        self.assertIn("github_url", response.context["form"].errors)

    def test_user_can_change_password_without_losing_session(self):
        self.client.force_login(self.owner)
        new_password = "Updated!TeamFinder2026"
        self.assertRedirects(self.client.post(reverse("users:change-password"), {
            "old_password": PASSWORD, "new_password1": new_password, "new_password2": new_password,
        }), reverse("users:detail", args=[self.owner.pk]))
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password(new_password))
        self.assertIn("_auth_user_id", self.client.session)

    def test_guest_navigation_and_favorite_access(self):
        self.assertRedirects(self.client.get("/"), reverse("projects:list"))
        self.assertContains(self.client.get(reverse("projects:list")), self.project.name)
        self.assertNotContains(self.client.get(reverse("projects:list")), 'class="project-fav-icon')
        self.assertEqual(self.client.get(reverse("users:list")).status_code, 200)
        detail = reverse("projects:detail", args=[self.project.pk])
        self.assertEqual(self.client.get(detail).status_code, 200)
        favorites = reverse("projects:favorites")
        self.assertRedirects(
            self.client.get(favorites), f"{reverse('users:login')}?next={favorites}",
        )
        toggle = reverse("projects:toggle-favorite", args=[self.project.pk])
        self.assertRedirects(self.client.post(toggle), f"{reverse('users:login')}?next={toggle}")

    def test_project_creation_prefill_and_author_permissions(self):
        self.client.force_login(self.owner)
        create = reverse("projects:create")
        self.assertFalse(self.client.get(create).context["is_edit"])
        invalid = self.client.post(create, {"name": "Планировщик", "status": "invalid"})
        self.assertIn("status", invalid.context["form"].errors)
        self.assertFalse(Project.objects.filter(name="Планировщик").exists())
        response = self.client.post(create, {"name": "Планировщик", "status": "open"})
        project = Project.objects.get(name="Планировщик")
        detail = reverse("projects:detail", kwargs={"project_id": project.pk})
        self.assertRedirects(response, detail)
        self.assertEqual(project.owner, self.owner)
        self.assertTrue(project.participants.filter(pk=self.owner.pk).exists())
        edit = reverse("projects:edit", args=[project.pk])
        edit_page = self.client.get(edit)
        self.assertTrue(edit_page.context["is_edit"])
        self.assertEqual(edit_page.context["form"].initial["name"], project.name)
        response = self.client.post(edit, {"name": "Новый план", "status": "closed"})
        self.assertRedirects(response, detail)
        project.refresh_from_db()
        self.assertEqual((project.name, project.status), ("Новый план", "closed"))
        self.client.force_login(self.member)
        response = self.client.post(edit, {"name": "Чужая правка", "status": "open"})
        self.assertEqual(response.status_code, 403)
        project.refresh_from_db()
        self.assertEqual((project.name, project.status), ("Новый план", "closed"))

    def test_participation_and_completion(self):
        detail = reverse("projects:detail", args=[self.project.pk])
        toggle = reverse("projects:toggle-participate", args=[self.project.pk])
        complete = reverse("projects:complete", args=[self.project.pk])
        self.client.force_login(self.member)
        self.assertTrue(self.client.post(toggle).json()["participant"])
        self.assertNotContains(self.client.get(detail), "Участники проекта")
        self.assertEqual(self.client.post(complete).status_code, 403)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(detail), self.member.get_full_name())
        self.assertEqual(self.client.post(complete).json()["project_status"], "closed")
        self.client.force_login(self.member)
        self.assertFalse(self.client.post(toggle).json()["participant"])
        self.assertEqual(self.client.post(toggle).status_code, 409)

    def test_favorites_are_private_and_csrf_protected(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.member)
        favorite = reverse("projects:toggle-favorite", args=[self.project.pk])
        self.assertEqual(client.post(favorite).status_code, 403)
        client.get(reverse("projects:list"))
        token = client.cookies["csrftoken"].value
        self.assertTrue(client.post(favorite, HTTP_X_CSRFTOKEN=token).json()["favorited"])
        self.assertIn(self.project, self.member.favorites.all())
        favorites = reverse("projects:favorites")
        self.assertContains(client.get(favorites), self.project.name)
        self.client.force_login(self.owner)
        self.assertNotContains(self.client.get(favorites), self.project.name)
        self.assertFalse(client.post(favorite, HTTP_X_CSRFTOKEN=token).json()["favorited"])
        self.assertNotIn(self.project, self.member.favorites.all())
        self.assertContains(client.get(favorites), "Пока нет избранных проектов")

    def test_four_user_filters(self):
        self.owner.favorites.add(self.other_project)
        self.member.favorites.add(self.project)
        self.project.participants.add(self.member)
        self.other_project.participants.add(self.owner)
        self.client.force_login(self.owner)
        expectations = {
            "owners-of-favorite-projects": {self.member},
            "owners-of-participating-projects": {self.owner, self.member},
            "interested-in-my-projects": {self.member},
            "participants-of-my-projects": {self.owner, self.member},
        }
        for key, expected in expectations.items():
            with self.subTest(filter=key):
                result = self.client.get(reverse("users:list"), {"filter": key})
                self.assertEqual(set(result.context["page_obj"].object_list), expected)
                self.assertEqual(result.context["active_filter"], key)

    def test_lists_paginate_and_sort_newest_first(self):
        Project.objects.bulk_create(
            [Project(owner=self.owner, name=f"Проект {number}") for number in range(13)],
        )
        User.objects.bulk_create(
            [User(email=f"new{index}@example.test", name="Имя", surname="Фамилия")
             for index in range(13)],
        )
        for model, url in ((Project, "projects:list"), (User, "users:list")):
            with self.subTest(model=model):
                first = self.client.get(reverse(url)).context["page_obj"]
                second = self.client.get(reverse(url), {"page": 2}).context["page_obj"]
                self.assertEqual(len(first.object_list), 12)
                self.assertEqual(len(second.object_list), 3)
                self.assertEqual(first.object_list[0], model.objects.first())

    def test_user_pagination_preserves_active_filter(self):
        extra_users = User.objects.bulk_create(
            [User(email=f"participant{index}@example.test", name="Имя", surname="Фамилия")
             for index in range(12)],
        )
        self.project.participants.add(*extra_users)
        self.client.force_login(self.owner)
        url = reverse("users:list")
        query = {"filter": "participants-of-my-projects"}
        first = self.client.get(url, query)
        second = self.client.get(url, {**query, "page": 2})
        self.assertContains(first, 'href="?filter=participants-of-my-projects&amp;page=2"')
        self.assertContains(first, 'aria-current="true"')
        self.assertEqual(list(second.context["page_obj"].object_list), [self.owner])
