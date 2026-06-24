from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.jira_sync.services.credentials import decrypt_token
from apps.projects.models import Project


@override_settings(SECRET_KEY="test-secret-key-for-jira-credential-encryption")
class JiraCredentialTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("admin", password="password")
        self.project = Project.objects.create(name="AML", code="aml")
        self.client.force_login(self.user)

    def test_token_is_encrypted_and_never_rendered(self):
        raw_token = "jira-secret-token-value"
        response = self.client.post(
            reverse("jira_sync:settings", args=[self.project.id]),
            {
                "jira_base_url": "https://example.atlassian.net",
                "jira_project_key": "AML",
                "username": "user@example.com",
                "auth_method": "token",
                "api_token": raw_token,
                "token_env_var": "JIRA_API_TOKEN",
                "password_env_var": "JIRA_PASSWORD",
                "api_search_path": "/rest/api/3/search/jql",
                "api_myself_path": "/rest/api/3/myself",
                "jql": "project = AML",
                "enabled": "on",
                "action": "save",
            },
        )
        self.assertEqual(response.status_code, 302)

        config = self.project.jira_config
        config.refresh_from_db()
        self.assertNotEqual(config.encrypted_api_token, raw_token)
        self.assertEqual(decrypt_token(config.encrypted_api_token), raw_token)

        page = self.client.get(reverse("jira_sync:settings", args=[self.project.id]))
        self.assertNotContains(page, raw_token)
        self.assertContains(page, "已保存加密 API Token")

    def test_blank_token_keeps_existing_encrypted_value(self):
        self.client.post(
            reverse("jira_sync:settings", args=[self.project.id]),
            {
                "jira_base_url": "https://example.atlassian.net",
                "jira_project_key": "AML",
                "username": "user@example.com",
                "auth_method": "token",
                "api_token": "first-token",
                "token_env_var": "JIRA_API_TOKEN",
                "password_env_var": "JIRA_PASSWORD",
                "api_search_path": "/rest/api/3/search/jql",
                "api_myself_path": "/rest/api/3/myself",
                "jql": "project = AML",
                "enabled": "on",
                "action": "save",
            },
        )
        config = self.project.jira_config
        original = config.encrypted_api_token

        self.client.post(
            reverse("jira_sync:settings", args=[self.project.id]),
            {
                "jira_base_url": "https://example.atlassian.net",
                "jira_project_key": "AML",
                "username": "new-user@example.com",
                "auth_method": "token",
                "api_token": "",
                "token_env_var": "JIRA_API_TOKEN",
                "password_env_var": "JIRA_PASSWORD",
                "api_search_path": "/rest/api/3/search/jql",
                "api_myself_path": "/rest/api/3/myself",
                "jql": "project = AML",
                "enabled": "on",
                "action": "save",
            },
        )
        config.refresh_from_db()
        self.assertEqual(config.encrypted_api_token, original)

    def test_password_authentication_is_encrypted_and_marked(self):
        response = self.client.post(
            reverse("jira_sync:settings", args=[self.project.id]),
            {
                "jira_base_url": "https://jira.internal.example",
                "jira_project_key": "AML",
                "username": "jira-user",
                "auth_method": "password",
                "password": "jira-account-password",
                "token_env_var": "JIRA_API_TOKEN",
                "password_env_var": "JIRA_PASSWORD",
                "api_search_path": "/rest/api/2/search",
                "api_myself_path": "/rest/api/2/myself",
                "jql": "project = AML",
                "enabled": "on",
                "action": "save",
            },
        )
        self.assertEqual(response.status_code, 302)
        config = self.project.jira_config
        config.refresh_from_db()
        self.assertEqual(config.auth_method, "password")
        self.assertEqual(config.credential_auth_method, "password")
        self.assertEqual(decrypt_token(config.encrypted_api_token), "jira-account-password")

    def test_switching_auth_method_requires_new_credential(self):
        self.client.post(
            reverse("jira_sync:settings", args=[self.project.id]),
            {
                "jira_base_url": "https://example.atlassian.net",
                "jira_project_key": "AML",
                "username": "user@example.com",
                "auth_method": "token",
                "api_token": "first-token",
                "token_env_var": "JIRA_API_TOKEN",
                "password_env_var": "JIRA_PASSWORD",
                "api_search_path": "/rest/api/3/search/jql",
                "api_myself_path": "/rest/api/3/myself",
                "jql": "project = AML",
                "enabled": "on",
                "action": "save",
            },
        )
        response = self.client.post(
            reverse("jira_sync:settings", args=[self.project.id]),
            {
                "jira_base_url": "https://example.atlassian.net",
                "jira_project_key": "AML",
                "username": "user@example.com",
                "auth_method": "password",
                "password": "",
                "token_env_var": "JIRA_API_TOKEN",
                "password_env_var": "JIRA_PASSWORD",
                "api_search_path": "/rest/api/3/search/jql",
                "api_myself_path": "/rest/api/3/myself",
                "jql": "project = AML",
                "enabled": "on",
                "action": "save",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "切换认证方式时")
