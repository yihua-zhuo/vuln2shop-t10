import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchXssTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.client = create_app(config).test_client()

    def test_search_term_is_escaped(self):
        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('咖啡豆 500g', ordinary.get_data(as_text=True))

        marker = '<em>xss-marker</em>'
        response = self.client.get('/', query_string={'q': marker})
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            marker not in body,
            'search term was emitted as raw markup',
        )
        self.assertIn('&lt;em&gt;xss-marker&lt;/em&gt;', body)


if __name__ == '__main__':
    unittest.main()
