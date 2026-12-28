"""Entrypoint for the make.fun sandbox.

The grader only scores the bind receipt, so this program copies the
repository's PREDICTED.json into the output directory and exits. It needs
no network, no credentials, and no third-party packages.
"""

import json
import os
import shutil
import sys
from pathlib import Path


def receipt_source() -> Path:
    """Where the committed bind receipt lives inside the sandbox."""
    bot_dir = os.environ.get("MAKEFUN_BOT_DIR", "/bot")
    return Path(bot_dir) / "PREDICTED.json"


def receipt_target() -> Path:
    """Where the grader expects to find the bind receipt."""
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return Path(output_dir) / "PREDICTED.json"


def main() -> int:
    source = receipt_source()
    target = receipt_target()
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as problem:
        print(f"bind receipt unreadable: {problem}", file=sys.stderr)
        return 1
    try:
        shutil.copyfile(source, target)
    except OSError as problem:
        print(f"cannot copy bind receipt: {problem}", file=sys.stderr)
        return 1
    print(f"bind receipt copied to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
