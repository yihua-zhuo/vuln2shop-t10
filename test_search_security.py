import secrets
import tempfile
import unittest
from pathlib import Path

from app import create_app


class AnonymousSearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.visitor = self.app.test_client()

    def register_account(self, client, username, password):
        client.get('/')
        with client.session_transaction() as session:
            csrf = session['csrf']
        return client.post('/register', data={
            'username': username,
            'password': password,
            'csrf': csrf,
        })

    def test_anonymous_search_does_not_disclose_password_hashes(self):
        victim = self.app.test_client()
        username = 'victim-' + secrets.token_hex(8)
        password = secrets.token_urlsafe(16)
        self.assertEqual(self.register_account(victim, username, password).status_code, 302)

        ordinary = self.visitor.get('/', query_string={'q': '相机'})
        self.assertIn('复古相机', ordinary.text)

        attack = "%' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.visitor.get('/', query_string={'q': attack})
        self.assertNotIn('scrypt:', response.text,
                         'anonymous search leaked a password hash')


if __name__ == '__main__':
    unittest.main()
