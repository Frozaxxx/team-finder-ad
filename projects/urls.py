from django.urls import path

from projects import views

app_name = "projects"

urlpatterns = [
    path("list/", views.ProjectListView.as_view(), name="list"),
    path("favorites/", views.FavoriteListView.as_view(), name="favorites"),
    path("create-project/", views.create_project, name="create"),
    path("<int:project_id>/", views.detail, name="detail"),
    path("<int:project_id>/edit/", views.edit_project, name="edit"),
    path("<int:project_id>/toggle-favorite/", views.toggle_favorite, name="toggle-favorite"),
    path(
        "<int:project_id>/toggle-participate/",
        views.toggle_participate,
        name="toggle-participate",
    ),
    path("<int:project_id>/complete/", views.complete_project, name="complete"),
]
