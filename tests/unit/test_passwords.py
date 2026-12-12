"""Pure password helper tests. They do not use HTTP or SQLite."""
import unittest

from src.server import hash_password, verify_password


class PasswordTests(unittest.TestCase):
    def test_hash_uses_fresh_salt_and_only_matches_correct_password(self):
        password = "Synthetic test password"
        first, second = hash_password(password), hash_password(password)
        self.assertNotEqual(first, second)
        self.assertNotIn(password, first)
        for stored in (first, second):
            self.assertTrue(verify_password(password, stored))
            self.assertFalse(verify_password("Different password", stored))

    def test_rejects_unsupported_or_malformed_stored_hashes(self):
        for stored in ("invalid", "", "unsupported$salt$digest"):
            with self.subTest(stored=stored):
                self.assertFalse(verify_password("Synthetic password", stored))
