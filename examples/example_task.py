"""
Sample tasks to try the v2 agent on.

Run directly:
    python examples/example_task.py
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from main import run  # noqa: E402

EXAMPLE_TASKS = [
    "Write a function `is_palindrome(s: str) -> bool` that ignores case, "
    "spaces, and punctuation when checking if a string is a palindrome.",

    "Write a function `flatten(nested: list) -> list` that flattens an "
    "arbitrarily nested list of lists into a single flat list.",

    "Write a function `parse_duration(s: str) -> int` that converts strings "
    "like '1h30m', '45m', '2h' into total seconds, raising ValueError on "
    "invalid input.",

    "Write a class `LRUCache` with `get(key)` and `put(key, value)` methods "
    "implementing a least-recently-used cache with a fixed capacity.",
]

if __name__ == "__main__":
    run(EXAMPLE_TASKS[0])
