"""Small live demo for the daily digest pipeline."""

import pytest

from cs329z_hw1 import adapters


EMAILS = [
    {
        "id": "demo-1",
        "thread_id": "demo-thread-1",
        "reply_to": None,
        "from": "ops@cardinal.example",
        "to": ["sam@cardinal.example"],
        "date": "2026-11-26T09:00:00Z",
        "subject": "Northstar Pipeline leak - call by 3 PM today",
        "body": "Sam, call the dispatcher by 3 PM today to approve the shutdown.",
    },
    {
        "id": "demo-2",
        "thread_id": "demo-thread-2",
        "reply_to": None,
        "from": "sales@deskblitz.example",
        "to": ["sam@cardinal.example"],
        "date": "2026-11-26T09:10:00Z",
        "subject": "DeskBlitz chairs: 50% off",
        "body": "Shop our holiday sale. Click here to unsubscribe.",
    },
]


@pytest.mark.live
def test_two_email_live_digest(live_lm):
    digest = adapters.run_daily_digest(EMAILS, live_lm)
    print(f"\nTwo-email digest:\n{digest}")

    assert digest.strip()
    assert len(digest.split()) <= 300
    assert "Northstar" in digest
    assert "DeskBlitz" not in digest
