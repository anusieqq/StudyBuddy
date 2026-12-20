import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from app import create_app


class AppearanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "appearance.sqlite"
        self.client = create_app(self.path).test_client()

    def tearDown(self):
        self.temp.cleanup()

    def test_palette_and_background_persist(self):
        self.assertEqual(self.client.get("/api/appearance").json["theme"], "classic")
        response = self.client.post("/api/appearance", json={"theme": "ocean", "background": "stars", "accent": "#456abc"})
        self.assertEqual(response.status_code, 200)
        reopened = create_app(self.path).test_client().get("/api/state").json["appearance"]
        self.assertEqual((reopened["theme"], reopened["background"]), ("ocean", "stars"))
        self.assertEqual(reopened["accent"], "#456abc")

    def test_custom_image_and_reset(self):
        self.assertEqual(self.client.post("/api/appearance", json={"theme": "classic", "background": "custom"}).status_code, 400)
        image = io.BytesIO()
        Image.new("RGB", (200, 100), "blue").save(image, format="PNG")
        image.seek(0)
        uploaded = self.client.post("/api/appearance/image", data={"image": (image, "background.png")})
        self.assertEqual(uploaded.status_code, 200)
        self.assertEqual(uploaded.json["background"], "custom")
        self.assertEqual(self.client.get("/api/appearance/image").mimetype, "image/jpeg")
        removed = self.client.delete("/api/appearance/image").json
        self.assertEqual(removed["background"], "plain")
        self.assertFalse(removed["has_image"])
        self.assertEqual(self.client.get("/api/appearance/image").status_code, 404)

    def test_initial_page_renders_saved_appearance(self):
        self.client.post('/api/appearance', json={'theme':'ocean','background':'stars','accent':'#123456'})
        html = self.client.get('/').get_data(as_text=True)
        self.assertIn('data-theme="ocean"', html)
        self.assertIn('data-background="stars"', html)
        self.assertIn('--user-accent:#123456', html)
        self.assertIn('data-initial-page', html)

    def test_initial_page_renders_equipped_cosmo_and_room(self):
        for item in ('coral', 'cap', 'stars', 'plant', 'floor_wood'):
            self.assertEqual(self.client.post('/api/cosmetics', json={'action':'equip','item':item}).status_code, 200)
        html = self.client.get('/').get_data(as_text=True)
        self.assertIn('data-cosmo-hat="cap"', html)
        self.assertIn('--cosmo-paint:#c47b58', html)
        self.assertIn('data-room-window="stars"', html)
        self.assertIn('--room-floor:#c79d71', html)
        self.assertIn('data-window="stars" class="selected"', html)
        self.assertIn('data-decor="plant" class="selected"', html)
        self.assertIn('data-cosmo-form="mini"', html)

    def test_invalid_choices_and_image(self):
        self.assertEqual(self.client.post("/api/appearance", json={"theme": "unknown", "background": "plain"}).status_code, 400)
        self.assertEqual(self.client.post("/api/appearance", json={"theme": "classic", "background": "plain", "accent": "red"}).status_code, 400)
        self.assertEqual(self.client.post("/api/appearance/image", data={"image": (io.BytesIO(b"bad"), "bad.png")}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
