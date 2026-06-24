from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.jira_sync.models import JiraQueryRun
from apps.jira_sync.services import import_query_results
from apps.projects.models import Project
from apps.reports.models import Report
from apps.reports.services import create_report


class JiraImportTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("jira-user")
        self.project = Project.objects.create(name="AML", code="aml")
        self.report = create_report(
            project=self.project, period_start=date(2026, 6, 15),
            period_end=date(2026, 6, 21), overall_status=Report.OverallStatus.GREEN,
            created_by=self.user,
        )
        self.run = JiraQueryRun.objects.create(
            project=self.project, executed_jql="project = AML", executed_by=self.user,
            result_count=1, results=[{"key": "AML-1", "fields": {
                "summary": "登录异常", "status": {"name": "处理中"},
                "priority": {"name": "P0"}, "assignee": {"displayName": "张三"},
                "components": [{"name": "登录"}],
            }}],
        )

    def test_selected_issue_is_imported_as_report_snapshot(self):
        record = import_query_results(
            query_run=self.run, report=self.report,
            issue_keys=["AML-1"], operator=self.user,
        )
        issue = self.report.jira_issues.get()
        self.assertEqual(record.imported_count, 1)
        self.assertEqual(issue.summary, "登录异常")
        self.assertEqual(issue.priority, "P0")

    def test_empty_selection_is_rejected(self):
        with self.assertRaises(ValidationError):
            import_query_results(
                query_run=self.run, report=self.report,
                issue_keys=[], operator=self.user,
            )
    def test_replace_existing_clears_report_issues_before_import(self):
        import_query_results(
            query_run=self.run, report=self.report,
            issue_keys=["AML-1"], operator=self.user,
        )
        second_run = JiraQueryRun.objects.create(
            project=self.project, executed_jql="project = AML AND priority = P1", executed_by=self.user,
            result_count=1, results=[{"key": "AML-2", "fields": {
                "summary": "second issue", "status": {"name": "Open"},
                "priority": {"name": "P1"}, "assignee": {"displayName": "Tester"},
                "components": [{"name": "module"}],
            }}],
        )

        import_query_results(
            query_run=second_run, report=self.report,
            issue_keys=["AML-2"], operator=self.user,
            replace_existing=True,
        )

        self.assertEqual(list(self.report.jira_issues.values_list("jira_key", flat=True)), ["AML-2"])

    def test_append_mode_keeps_existing_report_issues(self):
        import_query_results(
            query_run=self.run, report=self.report,
            issue_keys=["AML-1"], operator=self.user,
        )
        second_run = JiraQueryRun.objects.create(
            project=self.project, executed_jql="project = AML AND priority = P1", executed_by=self.user,
            result_count=1, results=[{"key": "AML-2", "fields": {
                "summary": "second issue", "status": {"name": "Open"},
                "priority": {"name": "P1"}, "assignee": {"displayName": "Tester"},
                "components": [{"name": "module"}],
            }}],
        )

        import_query_results(
            query_run=second_run, report=self.report,
            issue_keys=["AML-2"], operator=self.user,
        )

        self.assertEqual(set(self.report.jira_issues.values_list("jira_key", flat=True)), {"AML-1", "AML-2"})
