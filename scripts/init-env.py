#!/usr/bin/env python3
"""Create a new demo environment without overwriting any existing credentials."""

import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parent.parent
if root.name != "Career-Fair-Partner-Portal":
    # Users may rename the extracted parent directory, but not the checkout root.
    raise SystemExit("Run from the Career-Fair-Partner-Portal project.")
target = root / ".env"
contents = (root / ".env.example").read_text(encoding="utf-8")
try:
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    print("Existing .env left unchanged.")
else:
    keys = {"DJANGO_SECRET_KEY": 48, "DEMO_ADMIN_PASSWORD": 24, "PGPASSWORD": 32}
    for key, count in keys.items():
        contents = contents.replace(
            f"{key}=generate-locally", f"{key}={secrets.token_urlsafe(count)}"
        )
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(contents)
    print("Created .env; demo credentials are stored there and not printed.")
