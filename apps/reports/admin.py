from django.contrib import admin
from .models import Report, ReportSection, ReportVersion, TestProgress

admin.site.register(Report)
admin.site.register(ReportSection)
admin.site.register(ReportVersion)
admin.site.register(TestProgress)
