"""Small identifier helpers used by local persistence.

No identifiers are derived from learner data.  UUIDv7 gives new sync-facing
records (quiz attempts and later outbox events) a time-ordered, globally
unique reference.
"""

from __future__ import annotations

import os
import time
import uuid


def uuid7() -> str:
    """Return a RFC 9562 UUIDv7 string."""
    timestamp_ms = int(time.time() * 1000) & ((1 << 48) - 1)
    random_a = int.from_bytes(os.urandom(2), "big") & 0x0FFF
    random_b = int.from_bytes(os.urandom(8), "big") & ((1 << 62) - 1)
    value = (timestamp_ms << 80) | (0x7 << 76) | (random_a << 64)
    value |= (0b10 << 62) | random_b
    return str(uuid.UUID(int=value))
