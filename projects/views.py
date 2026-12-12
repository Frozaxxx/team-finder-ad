from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST
from django.views.generic import ListView

from projects.forms import ProjectForm
from projects.models import Project
from team_finder.constants import LIST_PAGE_SIZE
from users.models import User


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
    is_owner = user.pk == project.owner_id
    is_participant = (
        user.is_authenticated and not is_owner
        and project.participants.filter(pk=user.pk).exists()
    )
    return render(request, "projects/project-details.html", {
        "project": project,
        "is_owner": is_owner,
        "participants": project.participants.all() if is_owner else (),
        "is_participant": is_participant,
        "can_toggle_participation": user.is_authenticated and not is_owner
        and (is_participant or project.status == Project.Status.OPEN),
        "is_favorite": user.is_authenticated and user.favorites.filter(pk=project_id).exists(),
    })


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def edit_project(request, project_id=None):
    is_post = request.method == "POST"
    project = None
    if project_id is not None:
        projects = Project.objects.select_for_update() if is_post else Project.objects.all()
        project = get_object_or_404(projects, pk=project_id)
        if project.owner_id != request.user.pk:
            return HttpResponseForbidden("Редактировать проект может только его автор.")
    form = ProjectForm(request.POST if is_post else None, instance=project)
    if not form.is_valid():
        return render(
            request, "projects/create-project.html",
            {"form": form, "is_edit": project_id is not None},
        )
    saved = form.save(commit=False)
    if project is None:
        saved.owner = request.user
    saved.save()
    if project is None:
        saved.participants.add(request.user)
    return redirect("projects:detail", project_id=saved.pk)


@login_required
@require_POST
@transaction.atomic
def toggle_favorite(request, project_id):
    user = User.objects.select_for_update().get(pk=request.user.pk)
    project = get_object_or_404(Project, pk=project_id)
    favorited = not user.favorites.filter(pk=project_id).exists()
    if favorited:
        user.favorites.add(project)
    else:
        user.favorites.remove(project)
    return JsonResponse({"status": "ok", "favorited": favorited})


@login_required
@require_POST
@transaction.atomic
def toggle_participate(request, project_id):
    project = get_object_or_404(Project.objects.select_for_update(), pk=project_id)
    if project.owner_id == request.user.pk:
        return JsonResponse(
            {"status": "error", "message": "Вы автор этого проекта."}, status=HTTPStatus.FORBIDDEN,
        )
    participating = project.participants.filter(pk=request.user.pk).exists()
    if participating:
        project.participants.remove(request.user)
    elif project.status == Project.Status.OPEN:
        project.participants.add(request.user)
    else:
        return JsonResponse(
            {"status": "error", "message": "Проект закрыт."}, status=HTTPStatus.CONFLICT,
        )
    return JsonResponse({"status": "ok", "participant": not participating})


@login_required
@require_POST
@transaction.atomic
def complete_project(request, project_id):
    project = get_object_or_404(Project.objects.select_for_update(), pk=project_id)
    if project.owner_id != request.user.pk:
        return JsonResponse(
            {"status": "error", "message": "Завершить проект может только его автор."},
            status=HTTPStatus.FORBIDDEN,
        )
    if project.status == Project.Status.OPEN:
        project.status = Project.Status.CLOSED
        project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": project.status})
