from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect

from apps.reports.selectors import get_report_detail
from .services import generate_mail_export


@login_required
def export_html(request, report_id):
    report = get_report_detail(report_id)
    try:
        export = generate_mail_export(report, request.user)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("reports:detail", report_id=report.id)
    response = HttpResponse(export.html_content, content_type="text/html; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="report-{report.id}.html"'
    return response
