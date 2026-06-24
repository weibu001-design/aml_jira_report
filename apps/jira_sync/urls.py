from django.urls import path

from . import views

app_name = "jira_sync"
urlpatterns = [
    path("", views.jira_home, name="home"),
    path("projects/<int:project_id>/query/", views.query_workspace, name="query"),
    path("projects/<int:project_id>/settings/", views.jira_settings, name="settings"),
    path("reports/<int:report_id>/sync/", views.sync_report, name="sync_report"),
]
