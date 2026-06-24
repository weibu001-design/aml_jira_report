from django.db import models
from django.conf import settings


class JiraConfiguration(models.Model):
    class AuthMethod(models.TextChoices):
        TOKEN = "token", "API Token"
        PASSWORD = "password", "密码"

    project = models.OneToOneField("projects.Project", on_delete=models.CASCADE, related_name="jira_config")
    jql = models.TextField("JQL", help_text="例如 project = DEMO AND priority = Highest")
    api_search_path = models.CharField("查询接口路径", max_length=120, default="/rest/api/2/search")
    username = models.CharField("JIRA 用户名/邮箱", max_length=160, blank=True)
    auth_method = models.CharField("认证方式", max_length=20, choices=AuthMethod.choices, default=AuthMethod.TOKEN)
    token_env_var = models.CharField("Token 环境变量名", max_length=80, default="JIRA_API_TOKEN")
    password_env_var = models.CharField("密码环境变量名", max_length=80, default="JIRA_PASSWORD")
    encrypted_api_token = models.TextField("加密登录凭据", blank=True, editable=False)
    credential_auth_method = models.CharField(max_length=20, choices=AuthMethod.choices, blank=True, default=AuthMethod.TOKEN, editable=False)
    credential_updated_at = models.DateTimeField(null=True, blank=True, editable=False)
    api_myself_path = models.CharField("登录测试接口路径", max_length=120, default="/rest/api/2/myself")
    enabled = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.project} JIRA 配置"

    @property
    def has_saved_token(self):
        return bool(self.encrypted_api_token)

    @property
    def saved_credential_label(self):
        return dict(self.AuthMethod.choices).get(self.credential_auth_method, "登录凭据")


class JiraIssueSnapshot(models.Model):
    report = models.ForeignKey("reports.Report", on_delete=models.CASCADE, related_name="jira_issues")
    jira_key = models.CharField(max_length=40)
    summary = models.CharField(max_length=500)
    status = models.CharField(max_length=120, blank=True)
    assignee = models.CharField(max_length=160, blank=True)
    module = models.CharField(max_length=160, blank=True)
    priority = models.CharField(max_length=80, blank=True)
    created_at_jira = models.DateTimeField(null=True, blank=True)
    raw_data = models.JSONField(default=dict)
    synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["jira_key"]
        constraints = [models.UniqueConstraint(fields=["report", "jira_key"], name="uniq_report_jira_issue")]


class JiraSyncLog(models.Model):
    class Status(models.TextChoices):
        SUCCESS = "success", "成功"
        FAILED = "failed", "失败"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="jira_sync_logs")
    report = models.ForeignKey("reports.Report", on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices)
    jql = models.TextField()
    issue_count = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class JiraQueryPreset(models.Model):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="jira_query_presets")
    name = models.CharField("方案名称", max_length=120)
    jql = models.TextField("JQL")
    is_default = models.BooleanField("默认方案", default=False)
    is_shared = models.BooleanField("项目成员共享", default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_default", "name"]
        constraints = [
            models.UniqueConstraint(fields=["project", "name"], name="uniq_project_jira_query_name")
        ]

    def __str__(self):
        return f"{self.project.name} - {self.name}"


class JiraQueryRun(models.Model):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="jira_query_runs")
    preset = models.ForeignKey(JiraQueryPreset, on_delete=models.SET_NULL, null=True, blank=True)
    executed_jql = models.TextField()
    results = models.JSONField(default=list)
    result_count = models.PositiveIntegerField(default=0)
    executed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ReportJiraImport(models.Model):
    report = models.ForeignKey("reports.Report", on_delete=models.CASCADE, related_name="jira_imports")
    query_run = models.ForeignKey(JiraQueryRun, on_delete=models.PROTECT, related_name="imports")
    imported_keys = models.JSONField(default=list)
    imported_count = models.PositiveIntegerField(default=0)
    imported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-imported_at"]
