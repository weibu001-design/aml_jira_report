from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.projects.models import Project
from apps.reports.models import Report, ReportSection
from apps.reports.services import create_report, publish_report, save_section


class PublishReportTests(TestCase):
    def test_publish_creates_immutable_version_snapshot(self):
        user = get_user_model().objects.create_user("tester", password="secret")
        project = Project.objects.create(name="AML", code="aml")
        report = create_report(
            project=project, period_start=date(2026, 6, 15),
            period_end=date(2026, 6, 21),
            overall_status=Report.OverallStatus.GREEN, created_by=user,
        )
        for section_type in ReportSection.Type.values:
            save_section(report=report, section_type=section_type, content=f"{section_type} 内容")

        publish_report(report, user)

        report.refresh_from_db()
        self.assertEqual(report.status, Report.Status.PUBLISHED)
        self.assertEqual(report.versions.count(), 1)
        self.assertIn("AML", report.versions.get().snapshot["title"])
