import tempfile
import unittest
import io
import json
import os
from pathlib import Path
from unittest.mock import patch

import pymupdf
from PIL import Image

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

    def test_portfolio_image_and_pdf(self):
        self.client.post("/api/career/profile", json={"name": "Łucja Nowak"})
        entry = self.add_entry("project", "Projekt")
        image = io.BytesIO()
        Image.new("RGB", (80, 60), "green").save(image, format="PNG")
        image.seek(0)
        path = f"/api/career/entries/{entry}/image"
        self.assertEqual(self.client.post(path, data={"image": (image, "project.png")}).status_code, 200)
        self.assertEqual(self.client.get(path).mimetype, "image/jpeg")
        payload = {"kind": "portfolio", "entry_ids": [entry], "style": "technical", "language": "pl"}
        html = self.client.post("/api/career/render", json=payload).json["html"]
        self.assertIn("layout-technical", html)
        self.assertIn("Projekty", html)
        self.assertIn("data:image/jpeg;base64,", html)
        response = self.client.post("/api/career/pdf", json=payload)
        self.assertEqual(response.mimetype, "application/pdf")
        with pymupdf.open(stream=response.data, filetype="pdf") as pdf:
            self.assertIn("Łucja", pdf[0].get_text())
            self.assertTrue(any(page.get_images() for page in pdf))
        draft = self.client.get("/api/career").json["drafts"]["portfolio"]
        self.assertEqual((draft["style"], draft["language"]), ("technical", "pl"))
        self.assertEqual(self.client.delete(path).status_code, 200)

    def test_optional_ai_intro(self):
        entry = self.add_entry("project", "Campus app")
        payload = {"kind": "cv", "entry_ids": [entry], "language": "pl"}
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            self.assertEqual(self.client.post("/api/career/intro", json=payload).status_code, 503)
        response = io.BytesIO(json.dumps({"choices": [{"message": {"content": "Student profile."}}]}).encode())
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test"}), patch("app.urlopen", return_value=response):
            result = self.client.post("/api/career/intro", json=payload)
        self.assertEqual(result.json["intro"], "Student profile.")

    def test_student_profile_fills_career_and_preserves_overrides(self):
        study = self.client.get('/api/state').json['student']['studies'][0]
        student = {'first_name':'Ada', 'last_name':'Nowak', 'email':'ada@example.edu', 'bio':'Student bio',
                   'studies':[study], 'active_index':0}
        self.assertEqual(self.client.post('/api/student', json=student).status_code, 200)
        career = self.client.get('/api/career').json
        self.assertEqual(career['profile']['name'], 'Ada Nowak')
        self.assertEqual(career['profile']['email'], 'ada@example.edu')
        self.assertEqual(career['student']['bio'], 'Student bio')
        self.client.post('/api/career/profile', json=career['profile'])
        student['first_name'] = 'Anna'
        self.client.post('/api/student', json=student)
        self.assertEqual(self.client.get('/api/career').json['profile']['name'], 'Anna Nowak')
        self.client.post('/api/career/profile', json={'name':'Professional name'})
        student['first_name'] = 'Maria'
        self.client.post('/api/student', json=student)
        self.assertEqual(self.client.get('/api/career').json['profile']['name'], 'Professional name')

    def test_selected_student_education_and_photo_in_document(self):
        student = self.client.get('/api/state').json['student']
        self.client.post('/api/student', json={'first_name':'Ada','last_name':'Nowak','studies':student['studies'],'active_index':0})
        photo = io.BytesIO()
        Image.new('RGB', (32, 32), 'blue').save(photo, 'PNG'); photo.seek(0)
        self.client.post('/api/student/photo', data={'photo':(photo, 'photo.png')})
        study_id = student['studies'][0]['id']
        payload = {'kind':'cv','entry_ids':[],'education_ids':[study_id],'include_photo':True}
        html = self.client.post('/api/career/render', json=payload).json['html']
        self.assertIn('Computer Science', html)
        self.assertIn('data:image/jpeg;base64,', html)
        draft = self.client.get('/api/career').json['drafts']['cv']
        self.assertEqual(draft['education_ids'], [study_id])
        self.assertTrue(draft['include_photo'])

    def test_language_skills_and_interests_in_documents(self):
        self.client.post('/api/career/profile', json={'name':'Alex Student'})
        ids = []
        for item in ({'kind':'language','label':'English','level':'C1'},
                     {'kind':'skill','label':'Python','level':'Advanced'},
                     {'kind':'interest','label':'Photography','level':''}):
            response = self.client.post('/api/career/tags', json=item)
            self.assertEqual(response.status_code, 200)
            ids.append(response.json['id'])
        self.assertEqual(self.client.post('/api/career/tags', json={'kind':'language','label':'German','level':'invalid'}).status_code, 400)
        html = self.client.post('/api/career/render', json={'kind':'cv','language':'pl','tag_ids':ids}).json['html']
        for value in ('Języki','English','C1','Python','Zaawansowany','Photography'):
            self.assertIn(value, html)
        self.assertEqual(set(self.client.get('/api/career').json['drafts']['cv']['tag_ids']), set(ids))
        self.client.delete('/api/career/tags/' + str(ids[0]))
        self.assertEqual(set(self.client.get('/api/career').json['drafts']['cv']['tag_ids']), set(ids[1:]))


if __name__ == "__main__":
    unittest.main()
