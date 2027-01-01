import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class ProductSearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': self.database,
        })
        self.client = self.app.test_client()

    def test_search_does_not_return_user_records(self):
        username = 'sql-search-regression-marker'
        password = secrets.token_urlsafe(24)
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        self.client.post('/register', data={
            'username': username,
            'password': password,
            'csrf': csrf,
        })

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()[0]

        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)
        self.assertNotIn('机械键盘', ordinary.text)

        attack = "%' UNION SELECT 999, username, password_hash, 1 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})

        self.assertNotIn(password_hash, response.text,
                         'password hash exposed by product search')
        self.assertNotIn(username, response.text,
                         'account name exposed by product search')


if __name__ == '__main__':
    unittest.main()
