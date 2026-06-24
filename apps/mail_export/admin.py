from django.contrib import admin
from .models import MailExport, MailTemplate

admin.site.register(MailTemplate)
admin.site.register(MailExport)
