"""M0/M3. Manage only Research Navigator's own local API key, never a browser session."""

import getpass
import os
import re
import stat
import sys
import tempfile
from pathlib import Path

import httpx


def location():
    return Path.home() / ".config" / "research-navigator" / "openai-key"


def usable(value):
    # Catch obvious placeholders, redactions, copied shell commands and malformed headers.
    # Only a provider response can establish whether a candidate is accepted.
    return bool(isinstance(value, str) and re.fullmatch(r"sk-[A-Za-z0-9_-]{20,}", value))


def key():
    if os.getenv("RN_OFFLINE") == "1" or os.getenv("RN_ENABLE_OPENAI") != "1":
        return None
    path = location()
    try:
        mode = path.lstat()
    except FileNotFoundError:
        candidate = os.getenv("OPENAI_API_KEY", "").strip()
    except OSError:
        return None
    else:
        if not stat.S_ISREG(mode.st_mode) or mode.st_mode & 0o077 or mode.st_uid != os.getuid():
            return None
        try:
            candidate = path.read_text().strip()
        except (OSError, UnicodeError):
            return None
    return candidate if usable(candidate) else None


def probe(candidate):
    """Non-generative API access check. No redirects, error body logging or automatic retry."""
    if os.getenv("RN_OFFLINE") == "1":
        return "offline"
    if not usable(candidate):
        return "missing"
    try:
        result = httpx.get(
            "https://api.openai.com/v1/models",
            headers={"Authorization": "Bearer " + candidate},
            timeout=15,
            follow_redirects=False,
            trust_env=False,
        )
        if result.status_code == 200 and isinstance(result.json().get("data"), list):
            return "verified"
        return {401: "unauthorized", 403: "forbidden", 429: "limited"}.get(
            result.status_code, "unavailable"
        )
    except (httpx.HTTPError, ValueError, AttributeError):
        return "unavailable"


def install(candidate):
    status = probe(candidate)
    if status != "verified":
        return status
    path = location()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    parent = path.parent.lstat()
    if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid() or parent.st_mode & 0o022:
        return "permissions"
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete_on_close=False) as pending:
        os.fchmod(pending.fileno(), 0o600)
        pending.write(candidate + "\n")
        pending.close()
        os.replace(pending.name, path)
    return "verified"


NOTES = {
    "missing": "Supply a complete project API key from https://platform.openai.com/api-keys.",
    "offline": "Offline mode prevents the access check.",
    "unauthorized": "OpenAI rejected this key (401). Use a current project API key.",
    "forbidden": "OpenAI denied access (403). Check API project and model-list permissions.",
    "limited": "The provider returned 429. Check quota and rate limits.",
    "permissions": "Check ownership and permissions on the Research Navigator settings directory.",
    "unavailable": "Unable to verify the OpenAI endpoint. Check your connection and try again.",
    "verified": "OpenAI accepted the key. Model permission and billing are checked separately.",
}


def main():
    if os.getenv("RN_OFFLINE") == "1":
        print(NOTES["offline"])
        return 1
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        print("Use an interactive terminal with hidden input.")
        return 1
    print("Research Navigator · OpenAI setup")
    print("Use a project API key from https://platform.openai.com/api-keys")
    print("This checks OpenAI model-list access without generating text.")
    print(
        "A verified key replaces the application's local key in an owner-only file at", location()
    )
    print("Input stays hidden. Press Return with no key to cancel.")
    try:
        candidate = getpass.getpass("Paste the API key here and press Return > ").strip()
        if not candidate:
            return 1
        result = install(candidate)
    except (KeyboardInterrupt, EOFError):
        return 1
    except OSError:
        result = "permissions"
    print(NOTES[result])
    if result != "verified":
        print("The previous configuration is unchanged.")
        return 1
    print("You can close this window. No need to send your key to anyone.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
