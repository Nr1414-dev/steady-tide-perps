"""Thin predicted.gg REST client shared by the bot and the binder.

Transport is curl because the paper venue's edge occasionally resets
long-lived Python HTTP connections; a fresh curl process per request has
been reliable. Only the standard library is used.
"""

import itertools
import json
import subprocess
import time

BASE_URL = "https://predicted.gg"
_counter = itertools.count(1)


class VenueError(RuntimeError):
    """Raised when predicted.gg refuses or garbles a request."""


def request(method, path, api_key=None, payload=None, timeout=45):
    """Send one JSON request and return the decoded response body."""
    command = ["curl", "-fsS", "--http1.1", "-m", str(timeout), "-X", method]
    if api_key:
        command += ["-H", "Authorization: Bearer " + api_key]
    if payload is not None:
        command += ["-H", "Content-Type: application/json"]
        command += ["-d", json.dumps(payload)]
    command.append(BASE_URL + path)
    last_failure = None
    for _attempt in range(2):  # one retry: the edge drops connections
        try:
            raw = subprocess.check_output(command, stderr=subprocess.STDOUT)
            return json.loads(raw.decode("utf-8"))
        except subprocess.CalledProcessError as failure:
            last_failure = failure
    detail = last_failure.output.decode("utf-8", "replace").strip()
    raise VenueError(f"{method} {path} failed: {detail[:300]}") from last_failure


def order_tag(commit8):
    """Race tag for one order: mf1.<commit8>.<monotonic counter>."""
    stamp = int(time.time() * 1000) % 100_000_000
    return f"mf1.{commit8}.{stamp}{next(_counter):03d}"
