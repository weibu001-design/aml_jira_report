from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.projects.models import Project
from .models import JiraConfiguration, JiraQueryPreset
from .services.credentials import encrypt_token


class ProjectJiraForm(forms.ModelForm):
    jira_base_url = forms.URLField(label="JIRA 地址", required=False, assume_scheme="https")

    class Meta:
        model = Project
        fields = ["jira_base_url", "jira_project_key"]


class JiraConfigurationForm(forms.ModelForm):
    api_token = forms.CharField(
        label="JIRA API Token", required=False,
        widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}),
        help_text="选择 API Token 认证时填写；留空表示保持已有凭据。",
    )
    password = forms.CharField(
        label="JIRA 密码", required=False,
        widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}),
        help_text="仅用于支持账号密码 Basic Auth 的 Jira Server/Data Center。",
    )
    clear_saved_credential = forms.BooleanField(label="清除已保存凭据", required=False)

    class Meta:
        model = JiraConfiguration
        fields = [
            "username", "auth_method", "api_token", "password",
            "clear_saved_credential", "token_env_var", "password_env_var",
            "api_search_path", "api_myself_path", "jql", "enabled",
        ]
        widgets = {"jql": forms.Textarea(attrs={"rows": 4})}

    def clean(self):
        cleaned = super().clean()
        token = cleaned.get("api_token")
        password = cleaned.get("password")
        auth_method = cleaned.get("auth_method")
        if token and password:
            raise ValidationError("API Token 和密码只能填写一种。")
        if auth_method == JiraConfiguration.AuthMethod.TOKEN and password:
            self.add_error("password", "当前选择的是 API Token 认证，请填写 API Token。")
        if auth_method == JiraConfiguration.AuthMethod.PASSWORD and token:
            self.add_error("api_token", "当前选择的是密码认证，请填写密码。")

        selected_secret = token if auth_method == JiraConfiguration.AuthMethod.TOKEN else password
        saved_for_other_method = (
            self.instance.encrypted_api_token
            and self.instance.credential_auth_method
            and self.instance.credential_auth_method != auth_method
        )
        if saved_for_other_method and not selected_secret and not cleaned.get("clear_saved_credential"):
            raise ValidationError("切换认证方式时，请输入对应的新凭据。")
        return cleaned

    def save(self, commit=True):
        config = super().save(commit=False)
        if self.cleaned_data.get("clear_saved_credential"):
            config.encrypted_api_token = ""
            config.credential_auth_method = ""
            config.credential_updated_at = None
        else:
            secret = (
                self.cleaned_data.get("api_token")
                if config.auth_method == JiraConfiguration.AuthMethod.TOKEN
                else self.cleaned_data.get("password")
            )
            if secret:
                config.encrypted_api_token = encrypt_token(secret)
                config.credential_auth_method = config.auth_method
                config.credential_updated_at = timezone.now()
        if commit:
            config.save()
        return config


class JiraQueryPresetForm(forms.ModelForm):
    class Meta:
        model = JiraQueryPreset
        fields = ["name", "jql", "is_default", "is_shared"]
        widgets = {"jql": forms.Textarea(attrs={"rows": 5})}

    def save(self, commit=True):
        preset = super().save(commit=False)
        if preset.is_default and preset.project_id:
            JiraQueryPreset.objects.filter(project=preset.project, is_default=True).exclude(pk=preset.pk).update(is_default=False)
        if commit:
            preset.save()
        return preset
