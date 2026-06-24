from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render

from apps.reports.forms import ReportForm
from apps.reports.models import ReportSection
from apps.reports.selectors import get_report_detail
from apps.reports.services import create_report, publish_report, save_section


def home(request):
    if not get_user_model().objects.exists():
        return redirect("accounts:setup")
    return redirect("reports:list") if request.user.is_authenticated else redirect("login")


@login_required
def report_list(request):
    reports = get_report_detail_queryset()
    return render(request, "reports/report_list.html", {"reports": reports})


def get_report_detail_queryset():
    from apps.reports.models import Report
    return Report.objects.select_related("project", "created_by")


@login_required
def report_create(request):
    initial = {"project": request.GET.get("project")} if request.method == "GET" and request.GET.get("project") else None
    form = ReportForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        report = create_report(created_by=request.user, **form.cleaned_data)
        return redirect("reports:edit", report_id=report.id)
    return render(request, "reports/report_form.html", {"form": form})


@login_required
def report_detail(request, report_id):
    report = get_report_detail(report_id)
    return render(request, "reports/report_detail.html", {"report": report, "project": report.project})


@login_required
def report_edit(request, report_id):
    report = get_report_detail(report_id)
    if report.status != report.Status.DRAFT:
        messages.error(request, "已发布报告不能继续编辑。")
        return redirect("reports:detail", report_id=report.id)
    if request.method == "POST":
        for section_type in ReportSection.Type.values:
            save_section(
                report=report, section_type=section_type,
                content=request.POST.get(section_type, "").strip(),
            )
        messages.success(request, "报告内容已保存。")
        return redirect("reports:detail", report_id=report.id)
    sections = {item.section_type: item.content for item in report.sections.all()}
    fields = [(value, label, sections.get(value, "")) for value, label in ReportSection.Type.choices]
    return render(request, "reports/report_edit.html", {"report": report, "fields": fields})


@login_required
def report_publish(request, report_id):
    report = get_report_detail(report_id)
    if request.method == "POST":
        try:
            publish_report(report, request.user)
            messages.success(request, "报告已发布并生成版本快照。")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
    return redirect("reports:detail", report_id=report.id)
