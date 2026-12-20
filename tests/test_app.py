import os
import io
import tempfile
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

    def test_pet_progress_and_decorations(self):
        pet = self.client.get("/api/state").json["pet"]
        self.assertEqual(pet["level"], 1)
        self.assertEqual(self.client.post("/api/pet", json={"action": "decorate", "decoration": "plant"}).status_code, 200)
        for _ in range(2):
            self.client.post("/api/decks", json={"topic": "Sorting"})
        self.assertEqual(self.client.get("/api/state").json["pet"]["level"], 2)
        self.assertEqual(self.client.post("/api/pet", json={"action": "decorate", "decoration": "plant"}).status_code, 200)
        for _ in range(2):
            self.client.post("/api/pet", json={"action": "interact"})
        pet = self.client.get("/api/state").json["pet"]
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
