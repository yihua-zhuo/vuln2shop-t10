import tempfile
import unittest
from pathlib import Path

from app import create_app


class OrderAuthorizationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.app = create_app(config)
        self.client = self.app.test_client()

    def post(self, url, data=None):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(
            url, data={**(data or {}), 'csrf': token}, follow_redirects=True,
        )

    def account(self, name):
        self.post('/register', {'username': name, 'password': 'password123'})
        return self.post('/login', {'username': name, 'password': 'password123'})

    def test_customer_cannot_read_another_customers_order(self):
        self.account('alice')
        self.post('/cart', {'product_id': '1', 'quantity': '2'})
        self.post('/checkout')

        self.post('/logout')
        self.account('bob')
        self.post('/cart', {'product_id': '3', 'quantity': '1'})
        self.post('/checkout')

        own_order = self.client.get('/orders/2')
        self.assertEqual(own_order.status_code, 200)
        self.assertIn('咖啡豆 500g × 1', own_order.get_data(as_text=True))
        self.assertIn('合计 ¥24.50', own_order.get_data(as_text=True))

        other_order = self.client.get('/orders/1')
        other_order_body = other_order.get_data(as_text=True)
        self.assertNotIn(
            '复古相机 × 2', other_order_body,
            "another customer's order details must not appear",
        )
        self.assertNotIn('合计 ¥398.00', other_order_body)


if __name__ == '__main__':
    unittest.main()
