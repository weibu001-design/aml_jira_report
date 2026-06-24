from django.shortcuts import get_object_or_404

from apps.reports.models import Report


def get_report_detail(report_id):
    queryset = (
        Report.objects.select_related("project", "created_by")
        .prefetch_related("sections", "test_progress_items")
    )
    return get_object_or_404(queryset, pk=report_id)


def get_project_reports(project):
    return Report.objects.filter(project=project).select_related("project", "created_by")
