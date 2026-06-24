from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from apps.common.models import TimeStampedModel


class Report(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "草稿"
        PUBLISHED = "published", "已发布"

    class OverallStatus(models.TextChoices):
        GREEN = "green", "正常"
        AMBER = "amber", "有风险"
        RED = "red", "严重风险"

    project = models.ForeignKey("projects.Project", on_delete=models.PROTECT, related_name="reports")
    period_start = models.DateField("周期开始")
    period_end = models.DateField("周期结束")
    overall_status = models.CharField("项目整体状态", max_length=10, choices=OverallStatus.choices)
    status = models.CharField("报告状态", max_length=12, choices=Status.choices, default=Status.DRAFT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_reports")
    published_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="published_reports")
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-period_end", "project__name"]
        constraints = [
            models.UniqueConstraint(fields=["project", "period_start", "period_end"], name="unique_project_report_period"),
            models.CheckConstraint(condition=Q(period_end__gte=F("period_start")), name="report_period_end_not_before_start"),
        ]

    @property
    def title(self):
        return f"{self.project.name} 周报（{self.period_start:%Y-%m-%d}～{self.period_end:%Y-%m-%d}）"

    def clean(self):
        if self.period_start and self.period_end and self.period_end < self.period_start:
            raise ValidationError("报告周期结束日期不能早于开始日期。")

    def __str__(self):
        return self.title


class ReportSection(TimeStampedModel):
    class Type(models.TextChoices):
        OVERALL_STATUS = "overall_status", "项目整体状态"
        HIGHLIGHT = "highlight", "Highlight 亮点"
        WEEKLY_PROGRESS = "weekly_progress", "本周测试进展"
        OVERALL_PROGRESS = "overall_progress", "整体测试进展"
        CRITICAL_ISSUES = "critical_issues", "当前严重问题"
        NEXT_WEEK_PLAN = "next_week_plan", "下周测试计划"

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="sections")
    section_type = models.CharField("模块", max_length=30, choices=Type.choices)
    content = models.TextField("内容", blank=True)

    class Meta:
        ordering = ["section_type"]
        constraints = [models.UniqueConstraint(fields=["report", "section_type"], name="unique_report_section_type")]


class ReportVersion(models.Model):
    report = models.ForeignKey(Report, on_delete=models.PROTECT, related_name="versions")
    version = models.PositiveIntegerField("版本号")
    snapshot = models.JSONField("报告快照")
    published_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="report_versions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version"]
        constraints = [models.UniqueConstraint(fields=["report", "version"], name="unique_report_version")]


class TestProgress(TimeStampedModel):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="test_progress_items")
    module_name = models.CharField("测试模块", max_length=120)
    total_cases = models.PositiveIntegerField("用例总数", default=0)
    executed_cases = models.PositiveIntegerField("已执行", default=0)
    passed_cases = models.PositiveIntegerField("通过", default=0)
    failed_cases = models.PositiveIntegerField("失败", default=0)
    blocked_cases = models.PositiveIntegerField("阻塞", default=0)

    class Meta:
        ordering = ["module_name"]
        constraints = [
            models.UniqueConstraint(fields=["report", "module_name"], name="unique_report_test_module"),
            models.CheckConstraint(condition=Q(executed_cases__lte=F("total_cases")), name="executed_cases_not_above_total"),
            models.CheckConstraint(condition=Q(executed_cases__gte=F("passed_cases") + F("failed_cases") + F("blocked_cases")), name="case_results_not_above_executed"),
        ]
