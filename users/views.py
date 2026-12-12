from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.db import transaction
from django.db.models import Count, Prefetch
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.generic import DetailView, ListView

from projects.models import Project

from .forms import LoginForm, ProfileForm, RegisterForm
from .models import Skill, User

USER_FILTERS = {
    "owners-of-favorite-projects": "owned_projects__interested_users",
    "owners-of-participating-projects": "owned_projects__participants",
    "interested-in-my-projects": "favorites__owner",
    "participants-of-my-projects": "participated_projects__owner",
}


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
    paginate_by = 12

    def get_queryset(self):
        users = User.objects.filter(is_active=True)
        requested_filter = self.request.GET.get("filter")
        self.active_filter = ""
        if self.request.user.is_authenticated and requested_filter in USER_FILTERS:
            self.active_filter = requested_filter
            users = users.filter(**{USER_FILTERS[requested_filter]: self.request.user}).distinct()
        return users

    def get_context_data(self, **kwargs):
        prefix = f"filter={self.active_filter}&" if self.active_filter else ""
        return super().get_context_data(
            active_filter=self.active_filter, query_prefix=prefix, **kwargs,
        )


class UserDetailView(DetailView):
    template_name = "users/user-details.html"
    context_object_name = "user"
    queryset = User.objects.filter(is_active=True).prefetch_related(
        "skills",
        Prefetch("owned_projects", queryset=Project.objects.annotate(
            participant_count=Count("participants"),
        ).order_by("-created_at", "-pk")),
    )


def register(request):
    form = RegisterForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        form.save()
        return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


@login_required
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
