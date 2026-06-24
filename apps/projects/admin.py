from django.contrib import admin
from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "jira_project_key", "is_active"]
    search_fields = ["name", "code", "jira_project_key"]
