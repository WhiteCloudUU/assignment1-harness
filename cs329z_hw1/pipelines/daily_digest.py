"""Problem 1.2: build a daily digest on top of the priority classifier.

Classify concurrently, drop ignore, treat unknown as normal, deduplicate threads,
and ask the LLM for a <=300-word digest that covers every urgent item.
"""

import json
from concurrent.futures import ThreadPoolExecutor

from cs329z_hw1.pipelines.priority import classify_priority
from cs329z_hw1.types import Email, LMCallable


PROMPT = """Write a morning email digest using only the emails below.

- Use at most 300 words.
- Put urgent items first and name every company, project, or site involved.
- Summarize normal items briefly.
- Omit ads, newsletters, mass announcements, and automated notices with no action.
- Return only the digest.
"""


def daily_digest(emails: list[Email], lm: LMCallable) -> str:
    if not emails:
        return "No emails today."

    with ThreadPoolExecutor(max_workers=min(8, len(emails))) as pool:
        categories = list(
            pool.map(lambda email: classify_priority(email, lm)["category"], emails)
        )

    threads = {}
    for email, category in zip(emails, categories):
        if category == "ignore":
            continue

        category = "urgent" if category == "urgent" else "normal"
        item = {
            "category": category,
            "from": email.get("from", ""),
            "date": email.get("date", ""),
            "subject": email.get("subject", ""),
            "body": email.get("body", "")[:2000],
        }
        thread_id = email.get("thread_id") or email.get("id")
        current = threads.get(thread_id)
        if current is None or (
            category == "urgent" and current["category"] != "urgent"
        ):
            threads[thread_id] = item

    items = sorted(
        threads.values(),
        key=lambda item: (item["category"] != "urgent", item["date"]),
    )
    messages = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": json.dumps(items, ensure_ascii=False)},
    ]
    return lm(messages)
