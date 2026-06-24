from django.conf import settings
from django.db import models


class MailTemplate(models.Model):
    name = models.CharField(max_length=120, unique=True)
    subject_template = models.CharField(max_length=240)
    html_template = models.TextField()
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class MailExport(models.Model):
    report = models.ForeignKey("reports.Report", on_delete=models.CASCADE, related_name="mail_exports")
    template = models.ForeignKey(MailTemplate, on_delete=models.PROTECT)
    subject = models.CharField(max_length=240)
    html_content = models.TextField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
