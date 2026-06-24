from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from apps.projects.models import Project
from apps.reports.models import Report
from apps.reports.selectors import get_report_detail
from .forms import JiraConfigurationForm, JiraQueryPresetForm, ProjectJiraForm
from .models import JiraConfiguration, JiraQueryPreset, JiraQueryRun
from .services import execute_query, import_query_results, issue_row, sync_report_issues, test_project_connection

@login_required
def jira_home(request):
    projects = (
        Project.objects
        .select_related("jira_config")
        .prefetch_related("jira_sync_logs")
        .order_by("name")
    )
    return render(request, "jira_sync/home.html", {"projects": projects})


@login_required
def query_workspace(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    presets = project.jira_query_presets.all()
    draft_reports = project.reports.filter(status=Report.Status.DRAFT)
    run = None
    preset_form = JiraQueryPresetForm()

    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "save_preset":
                preset_form = JiraQueryPresetForm(request.POST)
                preset_form.instance.project = project
                preset_form.instance.created_by = request.user
                if preset_form.is_valid():
                    preset_form.save()
                    messages.success(request, "查询方案已保存。")
                    return redirect("jira_sync:query", project_id=project.id)
            elif action == "query":
                preset = None
                preset_id = request.POST.get("preset_id")
                if preset_id:
                    preset = get_object_or_404(JiraQueryPreset, pk=preset_id, project=project)
                jql = request.POST.get("jql", "").strip() or (preset.jql if preset else "")
                run = execute_query(project=project, jql=jql, operator=request.user, preset=preset)
                messages.success(request, f"查询完成，共找到 {run.result_count} 条 Issue。")
            elif action == "import":
                run = get_object_or_404(JiraQueryRun, pk=request.POST.get("run_id"), project=project)
                report = get_object_or_404(draft_reports, pk=request.POST.get("report_id"))
                replace_existing = request.POST.get("import_mode") == "replace"
                record = import_query_results(
                    query_run=run, report=report,
                    issue_keys=request.POST.getlist("issue_keys"), operator=request.user,
                    replace_existing=replace_existing,
                )
                messages.success(request, f"已向报告导入 {record.imported_count} 条 Issue。")
                return redirect("reports:detail", report_id=report.id)
        except (ValidationError, Exception) as exc:
            messages.error(request, f"操作失败：{exc}")

    if run is None and request.GET.get("run"):
        run = get_object_or_404(JiraQueryRun, pk=request.GET["run"], project=project)
    context = {
        "project": project, "presets": presets, "draft_reports": draft_reports,
        "run": run, "preview_rows": [issue_row(item) for item in run.results] if run else [],
        "preset_form": preset_form,
    }
    return render(request, "jira_sync/query_workspace.html", context)


@login_required
@transaction.atomic
def jira_settings(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    config, _ = JiraConfiguration.objects.get_or_create(
        project=project,
        defaults={"jql": f"project = {project.jira_project_key}" if project.jira_project_key else ""},
    )
    project_form = ProjectJiraForm(request.POST or None, instance=project)
    config_form = JiraConfigurationForm(request.POST or None, instance=config)
    if request.method == "POST" and project_form.is_valid() and config_form.is_valid():
        project_form.save()
        config = config_form.save()
        if request.POST.get("action") == "save_test":
            try:
                profile = test_project_connection(project)
                name = profile.get("displayName") or profile.get("emailAddress") or config.username
                messages.success(request, f"JIRA 配置已保存，连接成功：{name}。")
            except Exception as exc:
                messages.error(request, f"配置已保存，但连接测试失败：{exc}")
                return redirect("jira_sync:settings", project_id=project.id)
        else:
            messages.success(request, "JIRA 配置已保存。")
        return redirect("jira_sync:query", project_id=project.id)
    return render(request, "jira_sync/settings.html", {
        "project": project, "project_form": project_form, "config_form": config_form,
    })


@login_required
def sync_report(request, report_id):
    report = get_report_detail(report_id)
    if request.method == "POST":
        try:
            count = sync_report_issues(report, request.user)
            messages.success(request, f"JIRA 同步完成，共 {count} 条问题。")
        except Exception as exc:
            messages.error(request, f"JIRA 同步失败：{exc}")
    return redirect("reports:detail", report_id=report.id)
