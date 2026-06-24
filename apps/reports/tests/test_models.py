import pytest
from django.core.exceptions import ValidationError

from apps.reports.models import ReportSection
from apps.reports.services import save_test_progress
from apps.reports.tests.factories import make_report

pytestmark = pytest.mark.django_db


def test_report_period_must_be_valid():
    report = make_report()
    report.period_end = report.period_start.replace(day=14)
    with pytest.raises(ValidationError):
        report.full_clean()


def test_report_section_is_unique_per_type():
    report = make_report()
    ReportSection.objects.create(
        report=report, section_type=ReportSection.Type.HIGHLIGHT, content="A"
    )
    duplicate = ReportSection(
        report=report, section_type=ReportSection.Type.HIGHLIGHT, content="B"
    )
    with pytest.raises(ValidationError):
        duplicate.full_clean()


def test_test_progress_validation():
    report = make_report()
    with pytest.raises(ValidationError, match="不能超过用例总数"):
        save_test_progress(
            report=report,
            module_name="登录",
            total_cases=10,
            executed_cases=11,
            passed_cases=10,
            failed_cases=1,
            blocked_cases=0,
        )

