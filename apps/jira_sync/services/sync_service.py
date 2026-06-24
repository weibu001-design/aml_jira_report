from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.dateparse import parse_datetime

from apps.audit.services import write_audit_log
from apps.jira_sync.models import (
    JiraIssueSnapshot,
    JiraQueryRun,
    JiraSyncLog,
    ReportJiraImport,
)
from apps.reports.models import Report
from .jira_client import JiraClient
from .credentials import resolve_credential


def _field_name(value):
    return (value or {}).get("displayName") or (value or {}).get("name") or ""


def _get_client(project):
    try:
        config = project.jira_config
    except Exception as exc:
        raise ValidationError("该项目尚未配置 JIRA。") from exc
    if not config.enabled:
        raise ValidationError("该项目的 JIRA 接入已经停用。")
    if not project.jira_base_url:
        raise ValidationError("请先填写 JIRA 地址。")
    credential = resolve_credential(config)
    if not credential:
        env_var = config.token_env_var if config.auth_method == config.AuthMethod.TOKEN else config.password_env_var
        raise ValidationError(f"请在 Web 页面保存登录凭据，或设置环境变量 {env_var}。")
    return config, JiraClient(
        project.jira_base_url, config.username, credential,
        config.api_search_path, config.api_myself_path,
    )


def test_project_connection(project):
    config, client = _get_client(project)
    return client.test_connection()


def execute_query(*, project, jql, operator, preset=None):
    if not jql.strip():
        raise ValidationError("JQL 不能为空。")
    config, client = _get_client(project)
    try:
        issues = client.search(jql.strip())
        run = JiraQueryRun.objects.create(
            project=project, preset=preset, executed_jql=jql.strip(),
            results=issues, result_count=len(issues), executed_by=operator,
        )
        JiraSyncLog.objects.create(
            project=project, status=JiraSyncLog.Status.SUCCESS,
            jql=jql.strip(), issue_count=len(issues),
        )
        return run
    except Exception as exc:
        JiraSyncLog.objects.create(
            project=project, status=JiraSyncLog.Status.FAILED,
            jql=jql.strip(), error_message=str(exc),
        )
        raise


def issue_row(issue):
    fields = issue.get("fields", {})
    components = fields.get("components") or []
    return {
        "key": issue.get("key", ""),
        "summary": fields.get("summary", ""),
        "status": _field_name(fields.get("status")),
        "assignee": _field_name(fields.get("assignee")),
        "module": ", ".join(x.get("name", "") for x in components),
        "priority": _field_name(fields.get("priority")),
        "created": fields.get("created", ""),
    }


@transaction.atomic
def import_query_results(*, query_run, report, issue_keys, operator, replace_existing=False):
    if query_run.project_id != report.project_id:
        raise ValidationError("查询结果和目标报告不属于同一个项目。")
    if report.status != Report.Status.DRAFT:
        raise ValidationError("只能向草稿报告导入 Issue。")
    selected = {key for key in issue_keys if key}
    issues = [issue for issue in query_run.results if issue.get("key") in selected]
    if not issues:
        raise ValidationError("请至少选择一个 Issue。")

    deleted_count = 0
    if replace_existing:
        deleted_count, _ = report.jira_issues.all().delete()

    for issue in issues:
        row = issue_row(issue)
        JiraIssueSnapshot.objects.update_or_create(
            report=report, jira_key=row["key"],
            defaults={
                "summary": row["summary"], "status": row["status"],
                "assignee": row["assignee"], "module": row["module"],
                "priority": row["priority"],
                "created_at_jira": parse_datetime(row["created"]) if row["created"] else None,
                "raw_data": issue,
            },
        )
    record = ReportJiraImport.objects.create(
        report=report, query_run=query_run,
        imported_keys=[issue["key"] for issue in issues],
        imported_count=len(issues), imported_by=operator,
    )
    write_audit_log(operator, "jira.issues_imported", report, {
        "query_run_id": query_run.id, "issue_count": len(issues),
        "mode": "replace" if replace_existing else "append",
        "deleted_count": deleted_count,
    })
    return record


@transaction.atomic
def sync_report_issues(report, operator):
    try:
        config = report.project.jira_config
    except Exception as exc:
        raise ValidationError("该项目尚未配置 JIRA。") from exc
    run = execute_query(project=report.project, jql=config.jql, operator=operator)
    return import_query_results(
        query_run=run, report=report,
        issue_keys=[issue.get("key") for issue in run.results],
        operator=operator,
    ).imported_count
