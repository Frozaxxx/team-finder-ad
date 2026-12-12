from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("list/", views.ProjectListView.as_view(), name="list"),
    path("favorites/", views.FavoriteListView.as_view(), name="favorites"),
    path("create-project/", views.edit_project, name="create"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/edit/", views.edit_project, name="edit"),
    path("<int:pk>/toggle-favorite/", views.toggle_favorite, name="toggle-favorite"),
    path("<int:pk>/toggle-participate/", views.toggle_participate, name="toggle-participate"),
    path("<int:pk>/complete/", views.complete_project, name="complete"),
]
