from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST
from django.views.generic import ListView

from team_finder.constants import LIST_PAGE_SIZE
from users.models import User

from .forms import ProjectForm
from .models import Project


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


def detail(request, pk):
    project = get_object_or_404(Project.objects.select_related("owner"), pk=pk)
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
        "is_favorite": user.is_authenticated and user.favorites.filter(pk=pk).exists(),
    })


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def edit_project(request, pk=None):
    is_post = request.method == "POST"
    project = None
    if pk is not None:
        projects = Project.objects.select_for_update() if is_post else Project.objects.all()
        project = get_object_or_404(projects, pk=pk)
        if project.owner_id != request.user.pk:
            return HttpResponseForbidden("Редактировать проект может только его автор.")
    form = ProjectForm(request.POST if is_post else None, instance=project)
    if form.is_valid():
        saved = form.save(commit=False)
        if project is None:
            saved.owner = request.user
        saved.save()
        if project is None:
            saved.participants.add(request.user)
        return redirect("projects:detail", pk=saved.pk)
    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": pk is not None},
    )


@login_required
@require_POST
@transaction.atomic
def toggle_favorite(request, pk):
    user = User.objects.select_for_update().get(pk=request.user.pk)
    project = get_object_or_404(Project, pk=pk)
    favorited = not user.favorites.filter(pk=pk).exists()
    if favorited:
        user.favorites.add(project)
    else:
        user.favorites.remove(project)
    return JsonResponse({"status": "ok", "favorited": favorited})


@login_required
@require_POST
@transaction.atomic
def toggle_participate(request, pk):
    project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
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
def complete_project(request, pk):
    project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
    if project.owner_id != request.user.pk:
        return JsonResponse(
            {"status": "error", "message": "Завершить проект может только его автор."},
            status=HTTPStatus.FORBIDDEN,
        )
    if project.status == Project.Status.OPEN:
        project.status = Project.Status.CLOSED
        project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": project.status})
