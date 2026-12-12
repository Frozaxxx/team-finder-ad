from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST
from django.views.generic import ListView

from projects.constants import ProjectStatus
from projects.forms import ProjectForm
from projects.models import Project
from team_finder.constants import LIST_PAGE_SIZE


class ProjectListView(ListView):
    template_name = "projects/project_list.html"
    context_object_name = "projects"
    queryset = Project.objects.select_related("owner").with_participant_count()
    paginate_by = LIST_PAGE_SIZE

    def get_queryset(self):
        projects = super().get_queryset()
        user = self.request.user
        if user.is_authenticated:
            favorite = user.favorites.filter(pk=OuterRef("pk"))
            projects = projects.annotate(is_favorite=Exists(favorite))
        return projects


class FavoriteListView(LoginRequiredMixin, ProjectListView):
    template_name = "projects/favorite_projects.html"
    paginate_by = None

    def get_queryset(self):
        return super().get_queryset().filter(interested_users=self.request.user)


def detail(request, project_id):
    project = get_object_or_404(Project.objects.select_related("owner"), pk=project_id)
    user = request.user
    is_owner = user == project.owner
    is_participant = (
        user.is_authenticated and not is_owner
        and user.participated_projects.filter(pk=project_id).exists()
    )
    return render(request, "projects/project-details.html", {
        "project": project,
        "is_owner": is_owner,
        "participants": project.participants.all() if is_owner else (),
        "is_participant": is_participant,
        "can_toggle_participation": user.is_authenticated and not is_owner
        and (is_participant or project.status == ProjectStatus.OPEN),
        "is_favorite": user.is_authenticated and user.favorites.filter(pk=project_id).exists(),
    })


@login_required
@require_http_methods(["GET", "POST"])
def create_project(request):
    form = ProjectForm(request.POST if request.method == "POST" else None)
    if not form.is_valid():
        return render(
            request, "projects/create-project.html", {"form": form, "is_edit": False},
        )
    with transaction.atomic():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        project.participants.add(request.user)
    return redirect("projects:detail", project_id=project.pk)


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def edit_project(request, project_id):
    is_post = request.method == "POST"
    projects = Project.objects.select_related("owner")
    if is_post:
        projects = projects.select_for_update(of=("self",))
    project = get_object_or_404(projects, pk=project_id)
    if project.owner != request.user:
        return HttpResponseForbidden("Редактировать проект может только его автор.")
    form = ProjectForm(request.POST if is_post else None, instance=project)
    if not form.is_valid():
        return render(
            request, "projects/create-project.html", {"form": form, "is_edit": True},
        )
    form.save()
    return redirect("projects:detail", project_id=project_id)


@login_required
@require_POST
@transaction.atomic
def toggle_favorite(request, project_id):
    project = get_object_or_404(Project.objects.select_for_update(), pk=project_id)
    favorites = request.user.favorites
    if favorites.filter(pk=project_id).exists():
        favorites.remove(project)
        return JsonResponse({"status": "ok", "favorited": False})
    favorites.add(project)
    return JsonResponse({"status": "ok", "favorited": True})


@login_required
@require_POST
@transaction.atomic
def toggle_participate(request, project_id):
    projects = Project.objects.select_related("owner").select_for_update(of=("self",))
    project = get_object_or_404(projects, pk=project_id)
    user = request.user
    if project.owner == user:
        return JsonResponse(
            {"status": "error", "message": "Вы автор этого проекта."}, status=HTTPStatus.FORBIDDEN,
        )
    participating = user.participated_projects.filter(pk=project_id).exists()
    if participating:
        project.participants.remove(user)
    elif project.status == ProjectStatus.OPEN:
        project.participants.add(user)
    else:
        return JsonResponse(
            {"status": "error", "message": "Проект закрыт."}, status=HTTPStatus.CONFLICT,
        )
    return JsonResponse({"status": "ok", "participant": not participating})


@login_required
@require_POST
@transaction.atomic
def complete_project(request, project_id):
    projects = Project.objects.select_related("owner").select_for_update(of=("self",))
    project = get_object_or_404(projects, pk=project_id)
    if project.owner != request.user:
        return JsonResponse(
            {"status": "error", "message": "Завершить проект может только его автор."},
            status=HTTPStatus.FORBIDDEN,
        )
    if project.status == ProjectStatus.OPEN:
        project.status = ProjectStatus.CLOSED
        project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": project.status})
