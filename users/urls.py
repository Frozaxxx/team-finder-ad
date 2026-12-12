from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.LoginPage.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("list/", views.UserListView.as_view(), name="list"),
    path("edit-profile/", views.edit_profile, name="edit-profile"),
    path("change-password/", views.ChangePasswordView.as_view(), name="change-password"),
    path("<int:user_id>/", views.UserDetailView.as_view(), name="detail"),
]
