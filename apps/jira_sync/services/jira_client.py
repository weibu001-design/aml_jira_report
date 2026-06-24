import httpx


class JiraClient:
    def __init__(self, base_url, username, token, search_path, myself_path="/rest/api/3/myself"):
        self.base_url = base_url.rstrip("/")
        self.search_path = search_path
        self.myself_path = myself_path
        self.auth = (username, token)

    def search(self, jql):
        response = httpx.post(
            f"{self.base_url}{self.search_path}",
            auth=self.auth,
            json={"jql": jql, "maxResults": 100, "fields": ["summary", "status", "assignee", "priority", "created", "components"]},
            headers={"Accept": "application/json"},
            timeout=30,
        )
        response.raise_for_status()
        return response.json().get("issues", [])

    def test_connection(self):
        response = httpx.get(
            f"{self.base_url}{self.myself_path}",
            auth=self.auth,
            headers={"Accept": "application/json"},
            timeout=20,
        )
        response.raise_for_status()
        return response.json()
