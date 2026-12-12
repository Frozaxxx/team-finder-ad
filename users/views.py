from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from django.views.generic import DetailView, ListView

from projects.models import Project
from team_finder.constants import LIST_PAGE_SIZE

from .constants import USER_FILTERS
from .forms import LoginForm, ProfileForm, RegisterForm
from .models import Skill, User


class LoginPage(LoginView):
    template_name = "users/login.html"
    authentication_form = LoginForm


class ChangePasswordView(PasswordChangeView):
    template_name = "users/change_password.html"

    def get_success_url(self):
        return reverse("users:detail", args=[self.request.user.pk])


class UserListView(ListView):
    template_name = "users/participants.html"
    context_object_name = "participants"
    paginate_by = LIST_PAGE_SIZE

    def get_queryset(self):
        users = User.objects.filter(is_active=True)
        requested_filter = self.request.GET.get("filter")
        self.active_filter = ""
        if self.request.user.is_authenticated and requested_filter in USER_FILTERS:
            self.active_filter = requested_filter
            _, relation = USER_FILTERS[requested_filter]
            users = users.filter(**{relation: self.request.user}).distinct()
        return users

    def get_context_data(self, **kwargs):
        filter_options = [(key, label) for key, (label, _) in USER_FILTERS.items()]
        return super().get_context_data(
            active_filter=self.active_filter, filter_options=filter_options, **kwargs,
        )


class UserDetailView(DetailView):
    template_name = "users/user-details.html"
    context_object_name = "user"
    queryset = User.objects.filter(is_active=True).prefetch_related(
        "skills",
        Prefetch("owned_projects", queryset=Project.objects.with_participant_count()),
    )


@require_http_methods(["GET", "POST"])
def register(request):
    form = RegisterForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        form.save()
        return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def edit_profile(request):
    is_post = request.method == "POST"
    form = ProfileForm(
        request.POST if is_post else None,
        request.FILES if is_post else None,
        instance=request.user,
    )
    if form.is_valid():
        with transaction.atomic():
            user = form.save()
            skills = [
                Skill.objects.get_or_create(name__iexact=name, defaults={"name": name})[0]
                for name in form.cleaned_data["skill_names"]
            ]
            user.skills.set(skills)
        return redirect("users:detail", pk=user.pk)
    return render(
        request, "users/edit_profile.html", {"form": form, "available_skills": Skill.objects.all()},
    )
