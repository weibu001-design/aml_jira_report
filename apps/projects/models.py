from django.db import models


class Project(models.Model):
    name = models.CharField("项目名称", max_length=120, unique=True)
    code = models.SlugField("项目编码", max_length=40, unique=True)
    jira_base_url = models.URLField("JIRA 地址", blank=True, default="")
    jira_project_key = models.CharField("JIRA Project Key", max_length=50, blank=True)
    is_active = models.BooleanField("启用", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "项目"
        verbose_name_plural = "项目"

    def __str__(self):
        return f"{self.name} ({self.code})"
