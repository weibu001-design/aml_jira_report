from django import forms

from apps.reports.models import Report


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ["project", "period_start", "period_end", "overall_status"]
        widgets = {
            "period_start": forms.DateInput(attrs={"type": "date"}),
            "period_end": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("period_start"), cleaned.get("period_end")
        if start and end and start > end:
            raise forms.ValidationError("报告周期开始日期不能晚于结束日期。")
        return cleaned
