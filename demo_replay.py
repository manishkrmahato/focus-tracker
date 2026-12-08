# demo_replay.py - Replays a pre-recorded CSV through the full classification
# and alert pipeline. Used by: python main.py --demo
# Can also be imported by test_alerts.py and pytest tests.

import time
from typing import Iterator

# Invented scenarios for testing. No recorded user activity.
DEMO_ROWS = [
    ("code", "Synthetic example: edit lesson.py", "", 2),
    ("chrome", "Synthetic Python tutorial for beginners - YouTube", "youtube.com", 3),
    ("chrome", "Synthetic funny cat compilation - YouTube", "youtube.com", 2),
    ("chrome", "Synthetic documentation - Python tutorial", "docs.python.org", 3),
    ("whatsapp", "Synthetic chat window", "", 2),
    ("notepad", "Synthetic session notes", "", 2),
]


def load_demo_rows() -> list[dict]:
    return [
        {"app": app, "title": title, "url": url, "wait_sec": wait}
        for app, title, url, wait in DEMO_ROWS
    ]


def iter_demo_activities(
    rows: list[dict],
    fast: bool = False
) -> Iterator[dict]:
    """
    Yields activity dicts from the demo rows.
    If fast=True, skips the wait (useful for tests).
    """
    for row in rows:
        if not fast:
            time.sleep(row["wait_sec"])
        yield {
            "app"      : row["app"],
            "title"    : row["title"],
            "url"      : row.get("url", ""),
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        }


def run_demo(
    classifier,
    notifier,
    analytics,
    log_fn,
    print_row_fn,
    fast: bool = False,
):
    """
    Full demo replay pipeline.
    Runs the same loop as main.py but feeds from DEMO_ROWS instead of live window.
    """
    rows = load_demo_rows()
    total = len(rows)

    print(f"\n[Demo] Replaying {total} synthetic activity records ...")
    if fast:
        print("[Demo] Fast mode - no delays\n")
    else:
        print("[Demo] Real-time pacing - watch the classification live!\n")

    last_rec  = None
    last_time = time.time()

    for i, act in enumerate(iter_demo_activities(rows, fast=fast), 1):
        now = time.time()

        # Finalise previous record
        if last_rec is not None:
            dur = now - last_time
            cat, _, _ = classifier.classify(
                last_rec["app"], last_rec["title"], last_rec.get("url", "")
            )
            analytics.record(cat, dur)
            log_fn(last_rec["timestamp"], last_rec["app"],
                   last_rec["title"], cat, dur)

        # Classify current
        cat, conf, reason = classifier.classify(
            act["app"], act["title"], act.get("url", "")
        )
        notifier.update(
            category=cat, confidence=conf, reason=reason,
            app=act["app"], title=act["title"]
        )

        print_row_fn(act, cat, conf, reason, i, total)

        last_rec  = act
        last_time = now

    # Finalise last
    if last_rec is not None:
        dur = time.time() - last_time
        cat, _, _ = classifier.classify(
            last_rec["app"], last_rec["title"], last_rec.get("url", "")
        )
        analytics.record(cat, dur)
        log_fn(last_rec["timestamp"], last_rec["app"],
               last_rec["title"], cat, dur)

    print("\n[Demo] Replay complete.\n")
