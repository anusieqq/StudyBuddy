import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from werkzeug.datastructures import MultiDict

from app import create_app


def picture(color):
    stream = io.BytesIO()
    Image.new('RGB', (32, 24), color).save(stream, 'PNG')
    stream.seek(0)
    return stream


class MediaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.client = create_app(Path(self.temp.name) / 'media.sqlite').test_client()

    def tearDown(self):
        self.temp.cleanup()

    def test_gallery_upload_select_and_delete(self):
        result = self.client.post('/api/media/student/1', data=MultiDict([
            ('images', (picture('red'), 'red.png')),
            ('images', (picture('blue'), 'blue.png')),
        ]))
        self.assertEqual(result.status_code, 200)
        images = result.json['images']
        self.assertEqual(len(images), 2)
        self.assertEqual(sum(i['active'] for i in images), 1)
        blue = next(i for i in images if i['name'] == 'blue.png')
        url = f"/api/media/student/1/{blue['id']}"
        self.assertEqual(self.client.post(url + '/use').status_code, 200)
        self.assertTrue(next(i for i in self.client.get('/api/media/student/1').json['images'] if i['id'] == blue['id'])['active'])
        with Image.open(io.BytesIO(self.client.get(url).data)) as image:
            self.assertEqual(image.size, (512, 512))
        remaining = self.client.delete(url).json['images']
        self.assertEqual(len(remaining), 1)
        self.assertTrue(remaining[0]['active'])

    def test_rejects_excess_and_invalid_images_without_partial_save(self):
        data = MultiDict([('images', (picture('red'), f'{i}.png')) for i in range(21)])
        self.assertEqual(self.client.post('/api/media/background/1', data=data).status_code, 400)
        data = MultiDict([('images', (picture('red'), 'ok.png')), ('images', (io.BytesIO(b'invalid'), 'bad.png'))])
        self.assertEqual(self.client.post('/api/media/background/1', data=data).status_code, 400)
        self.assertEqual(self.client.get('/api/media/background/1').json['images'], [])
