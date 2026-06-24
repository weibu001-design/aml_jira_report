from django.template import Context, Template
from .models import MailExport, MailTemplate


def generate_mail_export(report, operator, template=None):
    template = template or MailTemplate.objects.filter(is_active=True).first()
    if template is None:
        raise ValueError("尚未配置启用的邮件模板。")
    context = Context({"report": report, "jira_issues": report.jira_issues.all(), "test_items": report.test_items.all()})
    return MailExport.objects.create(
        report=report,
        template=template,
        subject=Template(template.subject_template).render(context),
        html_content=Template(template.html_template).render(context),
        created_by=operator,
    )
