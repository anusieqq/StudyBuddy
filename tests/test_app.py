import os
import io
import tempfile
import sqlite3
from contextlib import closing
import unittest
from pathlib import Path
from unittest.mock import patch
import pymupdf

from app import create_app


class StudyBuddyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"OPENAI_API_KEY": ""})
        self.env.start()
        self.app = create_app(Path(self.temp.name) / "test.sqlite")
        self.client = self.app.test_client()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def test_dashboard_and_demo_sources(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        state = self.client.get("/api/state").json
        self.assertEqual(state["profile"]["university"], "Cosmos University")
        self.assertEqual(len(state["sources"]), 3)
        self.assertEqual(self.client.get(state["sources"][0]["url"]).status_code, 200)

    def test_grounded_chat_and_no_match(self):
        result = self.client.post("/api/chat", json={"question": "Jakie dokumenty na stypendium socjalne?"}).json
        self.assertEqual(result["mode"], "demo")
        self.assertIn("formularza", result["answer"])
        self.assertEqual(result["sources"][0]["url"], "/demo/scholarships")
        missing = self.client.post("/api/chat", json={"question": "xyzzy completely unknown"}).json
        self.assertEqual(missing["sources"], [])

    def test_profile_and_manual_event(self):
        self.assertEqual(self.client.post("/api/profile", json={"major": "Physics", "year": 3, "university": "Example", "subjects": "Optics"}).status_code, 200)
        self.assertEqual(self.client.post("/api/events", json={"title": "Optics exam", "day": "2030-05-10"}).status_code, 200)
        state = self.client.get("/api/state").json
        self.assertEqual(state["profile"]["subjects"], "Optics")
        self.assertTrue(any(e["title"] == "Optics exam" for e in state["events"]))

    def test_deadline_edit_duplicate_and_delete(self):
        payload = {"title": "Optics exam", "day": "2030-05-10"}
        self.assertFalse(self.client.post("/api/events", json=payload).json["duplicate"])
        self.assertTrue(self.client.post("/api/events", json=payload).json["duplicate"])
        event = next(e for e in self.client.get("/api/state").json["events"] if e["title"] == payload["title"])
        path = f"/api/events/{event['id']}"
        self.assertEqual(self.client.post(path, json={"title": "Optics retake", "day": "2030-05-11"}).status_code, 200)
        self.assertEqual(self.client.post(path, json={"title": "", "day": "bad"}).status_code, 400)
        self.assertEqual(self.client.delete(path).status_code, 200)
        self.assertEqual(self.client.delete(path).status_code, 404)

    def test_remove_source_removes_imported_dates(self):
        class Response:
            headers = type("Headers", (), {"get_content_charset": lambda self: "utf-8"})()
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self, size):
                return b"<title>Physics office</title><p>Lab registration closes 2030-04-12.</p>"
        with patch("app.urlopen", return_value=Response()):
            self.client.post("/api/sources", json={"url": "https://example.edu/physics"})
        state = self.client.get("/api/state").json
        source = next(s for s in state["sources"] if s["title"] == "Physics office")
        self.assertEqual(self.client.delete(f"/api/sources/{source['id']}").status_code, 200)
        self.assertFalse(any(e["source"] == source["url"] for e in self.client.get("/api/state").json["events"]))

    def test_sources_follow_university(self):
        class Response:
            headers = type("Headers", (), {"get_content_charset": lambda self: "utf-8"})()
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self, size):
                return b"<title>Physics office</title><p>Lab registration closes 2030-04-12.</p>"
        def change_university(name):
            self.client.post("/api/profile", json={"university": name, "major": "Physics", "year": 2})
        url = "https://example.edu/physics"
        change_university("University A")
        with patch("app.urlopen", return_value=Response()):
            self.client.post("/api/sources", json={"url": url})
        change_university("University B")
        state = self.client.get("/api/state").json
        self.assertEqual(state["sources"], [])
        self.assertFalse(any(e["source"] == url for e in state["events"]))
        with patch("app.urlopen", side_effect=OSError):
            chat = self.client.post("/api/chat", json={"question": "Lab registration closes"}).json
        self.assertEqual(chat["mode"], "web unavailable")
        self.assertTrue(all(source["url"] != url for source in chat["sources"]))
        with patch("app.urlopen", return_value=Response()):
            self.client.post("/api/sources", json={"url": url})
        source = self.client.get("/api/state").json["sources"][0]
        self.client.delete(f"/api/sources/{source['id']}")
        change_university("university a")
        self.assertEqual(self.client.get("/api/state").json["sources"][0]["url"], url)

    def test_existing_database_source_migration(self):
        path = Path(self.temp.name) / "legacy.sqlite"
        with closing(sqlite3.connect(path)) as connection:
            connection.executescript("""
                CREATE TABLE profile(id INTEGER PRIMARY KEY, major TEXT, year INTEGER, university TEXT);
                INSERT INTO profile VALUES(1,'Physics',2,'Legacy University');
                CREATE TABLE sources(id INTEGER PRIMARY KEY, title TEXT, url TEXT UNIQUE, body TEXT, demo INTEGER DEFAULT 0);
                INSERT INTO sources VALUES(1,'Physics','https://example.edu/physics','Physics office information.',0);
            """)
        migrated = create_app(path).test_client()
        self.assertEqual(migrated.get("/api/state").json["sources"][0]["title"], "Physics")
        self.assertEqual(create_app(path).test_client().get("/api/state").json["sources"][0]["title"], "Physics")

    def test_deck_difficulty_and_deletion(self):
        notes = "Algorytm sortowania porządkuje elementy według ustalonego klucza."
        basic = self.client.post("/api/decks", json={"text": notes, "difficulty": "Basic"}).json
        advanced = self.client.post("/api/decks", json={"text": notes, "difficulty": "Advanced"}).json
        self.assertTrue(basic["cards"][0]["question"].startswith("Uzupełnij"))
        self.assertNotEqual(basic["cards"][0]["answer"], advanced["cards"][0]["answer"])
        self.assertEqual(self.client.delete(f"/api/decks/{basic['id']}").status_code, 200)
        self.assertEqual(self.client.get(f"/api/decks/{basic['id']}").status_code, 404)
        self.assertEqual(self.client.post("/api/events", json={"title": "Bad", "day": "invalid"}).status_code, 400)

    def test_deck_origins_and_persistence(self):
        for data, origin in [
            ({"text": "Quicksort partitions elements around a pivot.", "topic": "Sorting"}, "Lecture material"),
            ({"topic": "Database systems", "difficulty": "Advanced"}, "Topic overview"),
            ({}, "General knowledge"),
        ]:
            response = self.client.post("/api/decks", json=data)
            self.assertEqual(response.status_code, 200)
            deck = response.json
            self.assertEqual(deck["origin"], origin)
            self.assertTrue(deck["cards"])
            self.assertEqual(self.client.get("/api/decks/" + str(deck["id"])).json["cards"], deck["cards"])

    def test_duel_memory(self):
        self.client.post("/api/duel", json={"topic": "Sorting", "score": 0.5, "missed": ["What is a pivot?"]})
        state = self.client.get("/api/state").json
        self.assertTrue(any(w["topic"] == "Sorting" for w in state["weak"]))
        self.assertEqual(state["mistakes"][0]["question"], "What is a pivot?")

    def test_duel_retry_does_not_duplicate_rewards(self):
        payload = {"session_id": "test-round", "topic": "Sorting", "score": 0.8, "missed": []}
        first = self.client.post("/api/duel", json=payload).json
        second = self.client.post("/api/duel", json=payload).json
        self.assertEqual(first["earned"], second["earned"])
        state = self.client.get("/api/state").json
        self.assertEqual(state["cosmetics"]["balance"], first["earned"])
        self.assertEqual(sum(a["topic"] == "Sorting" for a in state["activity"]), 1)

    def test_pet_progress_and_decorations(self):
        pet = self.client.get("/api/state").json["pet"]
        self.assertEqual(pet["level"], 1)
        self.assertEqual(self.client.post("/api/pet", json={"action": "decorate", "decoration": "plant"}).status_code, 200)
        for _ in range(2):
            self.client.post("/api/decks", json={"topic": "Sorting"})
        self.assertEqual(self.client.get("/api/state").json["pet"]["level"], 1)
        for i in range(2):
            self.client.post("/api/duel", json={"topic":"Sorting","score":1,"session_id":f"study-{i}"})
        self.assertEqual(self.client.get("/api/state").json["pet"]["level"], 2)
        self.assertEqual(self.client.post("/api/pet", json={"action": "decorate", "decoration": "plant"}).status_code, 200)
        for _ in range(2):
            self.client.post("/api/pet", json={"action": "interact"})
        pet = self.client.get("/api/state").json["pet"]
        self.assertEqual(pet["xp"], 60)
        self.assertEqual(pet["decoration"], "plant")
        self.assertEqual(pet["interactions"], 1)

    def test_study_points_and_cosmetics(self):
        self.assertEqual(self.client.get("/api/state").json["cosmetics"]["balance"], 0)
        deck = self.client.post("/api/decks", json={"topic": "Sorting"}).json
        review = "/api/decks/" + str(deck["id"]) + "/review"
        self.assertEqual(self.client.post(review, json={}).json["earned"], 10)
        self.assertEqual(self.client.post(review, json={}).json["earned"], 0)
        self.assertEqual(self.client.post("/api/cosmetics", json={"action": "equip", "item": "coral"}).status_code, 200)
        self.client.post("/api/duel", json={"topic": "Sorting", "score": 1, "missed": []})
        self.assertEqual(self.client.post("/api/cosmetics", json={"action": "buy", "item": "coral"}).status_code, 200)
        state = self.client.get("/api/state").json["cosmetics"]
        self.assertEqual(state["balance"], 30)
        self.assertEqual(state["equipped"]["paint"], "coral")
        self.assertEqual(self.client.post("/api/cosmetics", json={"action": "equip", "item": "sage"}).status_code, 200)
        self.assertEqual(self.client.post("/api/cosmetics", json={"action": "equip", "item": "coral"}).status_code, 200)
        self.assertEqual(self.client.get("/api/state").json["cosmetics"]["balance"], 30)

    def test_free_customization_collection(self):
        shop = self.client.get("/api/state").json["cosmetics"]
        self.assertTrue(shop["free_testing"])
        self.assertGreater(len(shop["items"]), 70)
        self.assertTrue(all(i["owned"] and i["cost"] == 0 for i in shop["items"]))
        for item in shop["items"]:
            self.assertEqual(self.client.post("/api/cosmetics", json={"action": "equip", "item": item["id"]}).status_code, 200)
        equipped = self.client.get("/api/state").json["cosmetics"]["equipped"]
        self.assertIn("wall", equipped)
        self.assertIn("chest", equipped)

    def test_pdf_material(self):
        with pymupdf.open() as pdf:
            page = pdf.new_page()
            page.insert_text((72, 72), "Quicksort partitions elements around a pivot.")
            content = pdf.tobytes()
        response = self.client.post("/api/decks", data={
            "file": (io.BytesIO(content), "lecture.pdf"), "difficulty": "Basic"
        }, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["origin"], "Lecture material")
        self.assertTrue(response.json["cards"])

    def test_photo_ocr_material(self):
        from PIL import Image
        image = io.BytesIO()
        Image.new("RGB", (100, 100), "white").save(image, format="PNG")
        image.seek(0)
        with patch("app.read_ocr", return_value="A pivot partitions a list."):
            response = self.client.post("/api/decks", data={
                "photo": (image, "notes.png"), "difficulty": "Basic"
            }, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["origin"], "Lecture material")

    def test_missing_ocr_explained(self):
        from PIL import Image
        image = io.BytesIO()
        Image.new("RGB", (100, 100), "white").save(image, format="PNG")
        image.seek(0)
        with patch("app.read_ocr", side_effect=ValueError("OCR requires Tesseract")):
            response = self.client.post("/api/decks", data={
                "photo": (image, "notes.png"), "difficulty": "Basic"
            }, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Tesseract", response.json["error"])

    def test_source_index_and_dates(self):
        class Response:
            headers = type("Headers", (), {"get_content_charset": lambda self: "utf-8"})()
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self, size):
                return b"<title>Physics office</title><p>Lab registration closes 2030-04-12.</p>"
        with patch("app.urlopen", return_value=Response()):
            result = self.client.post("/api/sources", json={"url": "https://example.edu/physics"})
        self.assertEqual(result.status_code, 200)
        state = self.client.get("/api/state").json
        self.assertTrue(any(e["day"] == "2030-04-12" for e in state["events"]))
        chat = self.client.post("/api/chat", json={"question": "When does lab registration close?"}).json
        self.assertEqual(chat["sources"][0]["url"], "https://example.edu/physics")


if __name__ == "__main__":
    unittest.main()
