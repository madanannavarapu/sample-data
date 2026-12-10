"""Masked check of Gyros Kitchen Meta credentials.

Prints which keys are set, never a secret value. Run: py check_env.py
Exit code 0 = ready to post, 1 = something required is missing.
"""
import os
import sys

REQUIRED = ("META_APP_ID", "META_APP_SECRET", "META_SYSTEM_USER_TOKEN", "FB_PAGE_ID", "IG_USER_ID")
OPTIONAL = ("WABA_ID", "WA_PHONE_NUMBER_ID", "AD_ACCOUNT_ID", "MEDIA_BASE_URL")
SECRET = {"META_APP_SECRET", "META_SYSTEM_USER_TOKEN"}


def load_dotenv(path=".env"):
    """Minimal .env reader, no dependency. Lines starting with # are comments."""
    if not os.path.exists(path):
        return False
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())
    return True


def shown(key):
    value = os.environ.get(key, "").strip()
    if not value:
        return "MISSING"
    if key in SECRET:
        return f"set (len {len(value)})"
    return value


def main():
    has_file = load_dotenv()
    print(f".env {'found' if has_file else 'NOT FOUND (copy .env.example)'}\n")
    missing = []
    for key in REQUIRED:
        state = shown(key)
        if state == "MISSING":
            missing.append(key)
        print(f"{'REQUIRED':9} {key:24} {state}")
    for key in OPTIONAL:
        print(f"{'optional':9} {key:24} {shown(key)}")
    if missing:
        print(f"\nNot ready. Missing: {', '.join(missing)}")
        return 1
    print("\nAll required values present. Next: one test Page post.")
    return 0


def _selftest():
    os.environ["META_SYSTEM_USER_TOKEN"] = "x" * 50
    os.environ["FB_PAGE_ID"] = "1234567890"
    assert shown("META_SYSTEM_USER_TOKEN") == "set (len 50)"  # secret never echoed
    assert shown("FB_PAGE_ID") == "1234567890"  # ids are fine to show
    assert shown("WABA_ID") == "MISSING"
    print("selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        sys.exit(main())
