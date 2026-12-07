"""Boundary coverage for password, email, digest, and argon2 helpers."""
import hashlib
import unittest

from security import HASHER, digest, valid_email, valid_password, verify

STRONG = 'Abcdef123456!'


class Digest(unittest.TestCase):
    def test_matches_sha256_hex(self):
        self.assertEqual(digest('abc'), hashlib.sha256(b'abc').hexdigest())

    def test_deterministic_and_diverging(self):
        self.assertEqual(digest('x'), digest('x'))
        self.assertNotEqual(digest('x'), digest('y'))


class ValidPassword(unittest.TestCase):
    def test_accepts_12_char_mixed(self):
        self.assertTrue(valid_password(STRONG))

    def test_rejects_short(self):
        self.assertFalse(valid_password('Ab1!'))

    def test_rejects_missing_class(self):
        self.assertFalse(valid_password('abcdef123456!'))
        self.assertFalse(valid_password('ABCDEF123456!'))
        self.assertFalse(valid_password('Abcdefghijk!'))
        self.assertFalse(valid_password('Abcdef123456'))

    def test_rejects_whitespace_symbol_and_overlong(self):
        self.assertFalse(valid_password('Abcdef12345\t'))
        self.assertFalse(valid_password('Abcdef123456!' * 11))

    def test_accepts_128_char(self):
        self.assertTrue(valid_password('Ab1!' * 32))


class ValidEmail(unittest.TestCase):
    def test_accepts_simple(self):
        self.assertTrue(valid_email('a@b.test'))

    def test_rejects_malformed(self):
        for value in ['a b@c.test', '@b.test', 'a@', 'a@b', 'a@b.', 'a b']:
            self.assertFalse(valid_email(value), value)

    def test_rejects_over_254(self):
        self.assertFalse(valid_email('a' * 250 + '@b.test'))


class Verify(unittest.TestCase):
    def test_roundtrip_and_reject(self):
        encoded = HASHER.hash(STRONG)
        self.assertTrue(encoded.startswith('$argon2id$'))
        self.assertTrue(verify(encoded, STRONG))
        self.assertFalse(verify(encoded, 'Wrong!Password123'))

    def test_garbage_hash_returns_false(self):
        self.assertFalse(verify('$argon2id$garbage', STRONG))
