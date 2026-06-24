from django.urls import path
from . import views

app_name = "mail_export"
urlpatterns = [path("reports/<int:report_id>/html/", views.export_html, name="html")]
