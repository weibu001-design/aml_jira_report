from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.projects.models import Project


class JiraWorkspaceViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("viewer", password="safe-password")
        self.project = Project.objects.create(name="AML", code="aml")
        self.client.force_login(self.user)

    def test_project_workspace_renders_sidebar(self):
        response = self.client.get(reverse("projects:workspace", args=[self.project.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "项目工作台")
        self.assertContains(response, "JIRA Issue 查询")

    def test_query_workspace_renders_query_and_import_controls(self):
        response = self.client.get(reverse("jira_sync:query", args=[self.project.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "高级 JQL")
        self.assertContains(response, "保存查询方案")

    def test_jira_settings_page_is_available_without_admin_site(self):
        response = self.client.get(reverse("jira_sync:settings", args=[self.project.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "JIRA 接入设置")
    def test_jira_home_groups_project_actions(self):
        response = self.client.get(reverse("jira_sync:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jira")
        self.assertContains(response, "Issue")
        self.assertContains(response, reverse("jira_sync:query", args=[self.project.id]))
        self.assertContains(response, reverse("jira_sync:settings", args=[self.project.id]))
