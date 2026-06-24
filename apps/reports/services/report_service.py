from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max, Sum
from django.utils import timezone

from apps.audit.services import write_operation_log
from apps.reports.models import Report, ReportSection, ReportVersion, TestProgress


@transaction.atomic
def create_report(*, project, period_start, period_end, overall_status, created_by):
    report = Report(
        project=project, period_start=period_start, period_end=period_end,
        overall_status=overall_status, created_by=created_by,
    )
    report.full_clean()
    report.save()
    return report


def save_section(*, report, section_type, content):
    section, _ = ReportSection.objects.update_or_create(
        report=report, section_type=section_type, defaults={"content": content},
    )
    return section


def save_test_progress(*, report, module_name, total_cases, executed_cases, passed_cases, failed_cases, blocked_cases):
    if executed_cases > total_cases:
        raise ValidationError("已执行用例不能超过用例总数。")
    if passed_cases + failed_cases + blocked_cases > executed_cases:
        raise ValidationError("测试结果数量不能超过已执行用例。")
    item, _ = TestProgress.objects.update_or_create(
        report=report, module_name=module_name,
        defaults={
            "total_cases": total_cases, "executed_cases": executed_cases,
            "passed_cases": passed_cases, "failed_cases": failed_cases,
            "blocked_cases": blocked_cases,
        },
    )
    item.full_clean()
    return item


def _build_snapshot(report):
    progress = list(report.test_progress_items.values(
        "module_name", "total_cases", "executed_cases", "passed_cases",
        "failed_cases", "blocked_cases",
    ))
    totals = report.test_progress_items.aggregate(
        total_cases=Sum("total_cases"), executed_cases=Sum("executed_cases"),
        passed_cases=Sum("passed_cases"), failed_cases=Sum("failed_cases"),
        blocked_cases=Sum("blocked_cases"),
    )
    totals = {key: value or 0 for key, value in totals.items()}
    totals["execution_rate"] = round(totals["executed_cases"] / totals["total_cases"] * 100, 2) if totals["total_cases"] else 0
    return {
        "title": report.title,
        "report": {
            "id": report.pk, "project_id": report.project_id,
            "project_name": report.project.name,
            "period_start": report.period_start.isoformat(),
            "period_end": report.period_end.isoformat(),
            "overall_status": report.overall_status,
        },
        "sections": {item.section_type: item.content for item in report.sections.all()},
        "test_progress": progress,
        "test_summary": totals,
        "jira_issues": list(report.jira_issues.values(
            "jira_key", "summary", "status", "assignee", "module", "priority",
        )),
    }


@transaction.atomic
def publish_report(report, operator=None, *, published_by=None, jira_issues=None):
    operator = operator or published_by
    if operator is None:
        raise ValidationError("发布人不能为空。")
    report = (
        Report.objects.select_for_update().select_related("project")
        .prefetch_related("sections", "test_progress_items", "jira_issues")
        .get(pk=report.pk)
    )
    if report.status != Report.Status.DRAFT:
        raise ValidationError("只有草稿报告可以发布。")
    section_map = {section.section_type: section.content.strip() for section in report.sections.all()}
    missing = [label for value, label in ReportSection.Type.choices if not section_map.get(value)]
    if missing:
        raise ValidationError(f"以下报告模块尚未填写：{'、'.join(missing)}")

    latest = ReportVersion.objects.filter(report=report).aggregate(value=Max("version"))["value"] or 0
    version = ReportVersion.objects.create(
        report=report, version=latest + 1,
        snapshot=_build_snapshot(report), published_by=operator,
    )
    report.status = Report.Status.PUBLISHED
    report.published_by = operator
    report.published_at = timezone.now()
    report.save(update_fields=["status", "published_by", "published_at", "updated_at"])
    write_operation_log(
        actor=operator, action="report.published", target_type="report",
        target_id=str(report.pk), details={"version": version.version},
    )
    return version
