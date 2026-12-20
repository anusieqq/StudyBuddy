import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app import create_app
from seed_study_examples import seed


class ExampleWorkspaceTests(unittest.TestCase):
    def test_examples_are_additive_and_idempotent(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'workspace.sqlite'
            app = create_app(path)
            client = app.test_client()
            client.post('/api/organizer/notes', json={'title':'My own note','body':'Keep this.'})
            self.assertTrue(seed(path))
            self.assertFalse(seed(path))
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT body FROM study_notes WHERE title='My own note'").fetchone()[0], 'Keep this.')
                self.assertEqual(db.execute("SELECT COUNT(*) FROM study_notes WHERE title='Database lecture 04 · normalization'").fetchone()[0], 1)
                self.assertGreater(db.execute('SELECT COUNT(*) FROM exam_tasks').fetchone()[0], 0)
                self.assertGreater(db.execute('SELECT COUNT(*) FROM career_tags').fetchone()[0], 0)
            html = client.get('/').get_data(as_text=True)
            self.assertIn('Example records included', html)
            self.assertIn('training-tabs', html)
            self.assertIn('data-page="duel"', html)
            self.assertEqual(client.get('/api/companion').status_code, 200)
