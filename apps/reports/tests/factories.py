from datetime import date

from django.contrib.auth import get_user_model

from apps.projects.models import Project
from apps.reports.models import Report, ReportSection
from apps.reports.services import create_report, save_section


def make_user(username="tester"):
    return get_user_model().objects.create_user(username=username, password="test")


def make_report(user=None):
    user = user or make_user()
    project = Project.objects.create(name="AML项目", code="aml")
    return create_report(
        project=project,
        period_start=date(2026, 6, 15),
        period_end=date(2026, 6, 21),
        overall_status=Report.OverallStatus.GREEN,
        created_by=user,
    )


def fill_all_sections(report):
    for section_type in ReportSection.Type.values:
        save_section(report=report, section_type=section_type, content=f"{section_type}内容")

