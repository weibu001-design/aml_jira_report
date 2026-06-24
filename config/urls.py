from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path("", include("apps.accounts.urls")),
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("projects/", include("apps.projects.urls")),
    path("reports/", include("apps.reports.urls")),
    path("jira/", include("apps.jira_sync.urls")),
    path("mail/", include("apps.mail_export.urls")),
    path("", include("apps.reports.urls_home")),
]
