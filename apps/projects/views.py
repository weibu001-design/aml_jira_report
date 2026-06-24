from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProjectForm
from .models import Project


@login_required
def project_list(request):
    projects = Project.objects.annotate(report_count=Count("reports"))
    return render(request, "projects/project_list.html", {"projects": projects})


@login_required
def project_create(request):
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save()
        return redirect("projects:workspace", project_id=project.id)
    return render(request, "projects/project_form.html", {"form": form})


@login_required
def project_workspace(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    reports = project.reports.select_related("created_by").all()[:8]
    latest_sync = project.jira_sync_logs.first()
    context = {
        "project": project,
        "reports": reports,
        "draft_count": project.reports.filter(status="draft").count(),
        "published_count": project.reports.filter(status="published").count(),
        "issue_count": sum(report.jira_issues.count() for report in reports),
        "latest_sync": latest_sync,
    }
    return render(request, "projects/project_workspace.html", context)
