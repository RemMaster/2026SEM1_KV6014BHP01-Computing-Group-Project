"""Truth-table coverage for the shared release rules."""
import unittest

from event_rules import display_status, is_public, release_at

PUBLISHED = {'status': 'published', 'publish_at': 0, 'details_at': 0}
OWNER_OK = {'status': 'active', 'review': 'approved'}


class ReleaseAt(unittest.TestCase):
    def test_max_of_publish_and_details(self):
        self.assertEqual(release_at({'publish_at': 5, 'details_at': 9}), 9)
        self.assertEqual(release_at({'publish_at': 9, 'details_at': 5}), 9)

    def test_none_falls_back_to_zero_semantics(self):
        self.assertEqual(release_at({'publish_at': None, 'details_at': None}), 0)
        self.assertEqual(release_at({'publish_at': None, 'details_at': 7}), 7)
        self.assertEqual(release_at({'publish_at': 7, 'details_at': None}), 7)
        self.assertEqual(release_at({'publish_at': 0, 'details_at': 0}), 0)


class IsPublic(unittest.TestCase):
    def test_true_when_published_active_approved_and_released(self):
        self.assertTrue(is_public(PUBLISHED, OWNER_OK, now=100))

    def test_false_for_each_violation(self):
        self.assertFalse(is_public(None, OWNER_OK, now=100))
        self.assertFalse(is_public(PUBLISHED, None, now=100))
        self.assertFalse(is_public({'status': 'draft', 'publish_at': 0, 'details_at': 0}, OWNER_OK, now=100))
        self.assertFalse(is_public(PUBLISHED, {'status': 'banned', 'review': 'approved'}, now=100))
        self.assertFalse(is_public(PUBLISHED, {'status': 'active', 'review': 'pending'}, now=100))

    def test_false_before_release_window(self):
        self.assertFalse(is_public({'status': 'published', 'publish_at': 200, 'details_at': 300}, OWNER_OK, now=100))
        self.assertTrue(is_public({'status': 'published', 'publish_at': 200, 'details_at': 300}, OWNER_OK, now=300))

    def test_display_status_rules(self):
        draft = {'status': 'draft', 'publish_at': 0, 'details_at': 0}
        self.assertEqual(display_status(draft, OWNER_OK, now=100), 'draft')
        self.assertEqual(display_status(PUBLISHED, {'status': 'banned', 'review': 'approved'}, now=100), 'unavailable')
        self.assertEqual(display_status(PUBLISHED, {'status': 'active', 'review': 'pending'}, now=100), 'unavailable')
        self.assertEqual(display_status({'status': 'published', 'publish_at': 200, 'details_at': 0}, OWNER_OK, now=100), 'scheduled')
        self.assertEqual(display_status({'status': 'published', 'publish_at': 200, 'details_at': 0}, OWNER_OK, now=300), 'published')
