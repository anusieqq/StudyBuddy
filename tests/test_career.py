import tempfile
import unittest
from pathlib import Path

from app import create_app


class CareerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app(Path(self.temp.name) / "career.sqlite")
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def add_entry(self, kind, title):
        response = self.client.post("/api/career/entries", json={"kind": kind, "title": title, "description": "My description"})
        self.assertEqual(response.status_code, 200)
        return response.json["id"]

    def test_select_different_entries_for_each_document(self):
        self.client.post("/api/career/profile", json={"name": "Alex Student", "headline": "Student"})
        project = self.add_entry("project", "Campus app")
        certificate = self.add_entry("certificate", "Python course")
        cv = self.client.post("/api/career/render", json={"kind": "cv", "intro": "My CV intro", "entry_ids": [certificate]}).json
        portfolio = self.client.post("/api/career/render", json={"kind": "portfolio", "intro": "My portfolio intro", "entry_ids": [project]}).json
        self.assertIn("Python course", cv["html"])
        self.assertNotIn("Campus app", cv["html"])
        self.assertIn("Campus app", portfolio["html"])
        self.assertNotIn("Python course", portfolio["html"])
        state = self.client.get("/api/career").json
        self.assertEqual(state["drafts"]["cv"]["entry_ids"], [certificate])
        self.assertEqual(state["drafts"]["portfolio"]["intro"], "My portfolio intro")

    def test_edit_and_delete_entry(self):
        entry = self.add_entry("achievement", "Award")
        self.client.post("/api/career/entries/" + str(entry), json={"kind": "achievement", "title": "New award"})
        self.assertEqual(self.client.get("/api/career").json["entries"][0]["title"], "New award")
        self.assertEqual(self.client.delete("/api/career/entries/" + str(entry)).status_code, 200)
        self.assertEqual(self.client.get("/api/career").json["entries"], [])

    def test_required_fields(self):
        self.assertEqual(self.client.post("/api/career/entries", json={"kind": "project", "title": ""}).status_code, 400)
        self.assertEqual(self.client.post("/api/career/render", json={"kind": "cv", "entry_ids": []}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
