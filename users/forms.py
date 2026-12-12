from django import forms
from django.contrib.auth import authenticate, password_validation
from django.contrib.auth.forms import BaseUserCreationForm

from .constants import SKILL_NAME_MAX_LENGTH
from .models import User


class RegisterForm(forms.ModelForm):
    password = forms.CharField(label="Пароль", strip=False, widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("name", "surname", "email")

    def clean_email(self):
        return User.objects.normalize_email(self.cleaned_data["email"])

    def _post_clean(self):
        super()._post_clean()
        if password := self.cleaned_data.get("password"):
            try:
                password_validation.validate_password(password, self.instance)
            except forms.ValidationError as error:
                self.add_error("password", error)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(label="Имейл", widget=forms.EmailInput(attrs={"autofocus": True}))
    password = forms.CharField(label="Пароль", strip=False, widget=forms.PasswordInput)

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user_cache = None

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")
        if email and password:
            self.user_cache = authenticate(
                self.request, email=User.objects.normalize_email(email), password=password,
            )
            if self.user_cache is None:
                raise forms.ValidationError("Неверный имейл или пароль.")
        return cleaned_data

    def get_user(self):
        return self.user_cache


class ProfileForm(forms.ModelForm):
    skill_names = forms.CharField(
        label="Навыки",
        required=False,
        help_text="Перечислите навыки через запятую. Удалите название, чтобы убрать навык.",
    )

    class Meta:
        model = User
        fields = ("name", "surname", "email", "avatar", "about", "phone", "github_url")
        widgets = {
            "avatar": forms.FileInput,
            "about": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["skill_names"] = ", ".join(
            self.instance.skills.values_list("name", flat=True),
        )

    def clean_email(self):
        return User.objects.normalize_email(self.cleaned_data["email"])

    def clean_skill_names(self):
        names = {}
        for entry in self.cleaned_data["skill_names"].split(","):
            if name := " ".join(entry.split()):
                if len(name) > SKILL_NAME_MAX_LENGTH:
                    raise forms.ValidationError(
                        f"Название навыка — не более {SKILL_NAME_MAX_LENGTH} символов.",
                    )
                names.setdefault(name.casefold(), name)
        return list(names.values())


class AdminUserCreationForm(BaseUserCreationForm):
    class Meta(BaseUserCreationForm.Meta):
        model = User
        fields = ("email", "name", "surname")
