from django import forms
from .models import Project


class ProjectForm(forms.ModelForm):
    jira_base_url = forms.URLField(label="JIRA 地址", required=False, assume_scheme="https")

    class Meta:
        model = Project
        fields = ["name", "code", "jira_base_url", "jira_project_key", "is_active"]
