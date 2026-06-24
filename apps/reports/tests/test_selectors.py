import pytest

from apps.reports.selectors import get_project_reports, get_report_detail
from apps.reports.tests.factories import fill_all_sections, make_report

pytestmark = pytest.mark.django_db


def test_report_detail_prefetches_related_data(django_assert_num_queries):
    report = make_report()
    fill_all_sections(report)

    with django_assert_num_queries(3):
        loaded = get_report_detail(report.pk)
        list(loaded.sections.all())
        list(loaded.test_progress_items.all())
        str(loaded.created_by)


def test_project_report_query():
    report = make_report()
    assert list(get_project_reports(report.project)) == [report]

