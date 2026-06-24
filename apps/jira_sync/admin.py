from django.contrib import admin
from .models import JiraConfiguration, JiraIssueSnapshot, JiraQueryPreset, JiraQueryRun, JiraSyncLog, ReportJiraImport

admin.site.register(JiraConfiguration)
admin.site.register(JiraIssueSnapshot)
admin.site.register(JiraSyncLog)
admin.site.register(JiraQueryPreset)
admin.site.register(JiraQueryRun)
admin.site.register(ReportJiraImport)
