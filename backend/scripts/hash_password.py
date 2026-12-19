"""Generate an ADMIN_PASSWORD_HASH value. Run from backend/: python scripts/hash_password.py"""

import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import hash_password  # noqa: E402

pw = getpass.getpass("New admin password: ")
if len(pw) < 12:
    sys.exit("Use at least 12 characters.")
if pw != getpass.getpass("Repeat password: "):
    sys.exit("Passwords do not match.")
print("\nADMIN_PASSWORD_HASH=" + hash_password(pw))
