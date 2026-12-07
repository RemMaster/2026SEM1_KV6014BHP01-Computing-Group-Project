"""One release rule shared by listings, detail pages, files and applications."""
import time


def release_at(event):
    return max(event['publish_at'] or 0, event['details_at'] or 0)


def is_public(event, owner, now=None):
    now = time.time() if now is None else now
    return bool(event and owner and event['status'] == 'published' and owner['status'] == 'active' and owner['review'] == 'approved' and release_at(event) <= now)


def display_status(event, owner, now=None):
    if event['status'] != 'published':
        return event['status']
    if owner['status'] != 'active' or owner['review'] != 'approved':
        return 'unavailable'
    return 'published' if is_public(event, owner, now) else 'scheduled'
