#!/usr/bin/env python3
"""time-capsule — Write encrypted messages to your future self."""

import argparse
import base64
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from cryptography.fernet import Fernet

DATA_DIR = Path.home() / ".time-capsule"
CAPSULES_FILE = DATA_DIR / "capsules.json"


def _get_fernet(password: str | None = None) -> Fernet:
    """Derive a Fernet key from a password or a stored key."""
    key_file = DATA_DIR / ".key"
    if password:
        key = base64.urlsafe_b64encode(
            hashlib.sha256(password.encode()).digest()
        )
        return Fernet(key)
    if key_file.exists():
        key = key_file.read_bytes()
    else:
        key = Fernet.generate_key()
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        key_file.write_bytes(key)
        key_file.chmod(0o600)
    return Fernet(key)


def _load_capsules() -> list[dict]:
    if not CAPSULES_FILE.exists():
        return []
    return json.loads(CAPSULES_FILE.read_text())


def _save_capsules(capsules: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CAPSULES_FILE.write_text(json.dumps(capsules, indent=2))
    CAPSULES_FILE.chmod(0o600)


def create(
    message: str,
    unlock_date: str,
    title: str = "",
    password: str | None = None,
) -> dict:
    """Create a new time capsule."""
    # Validate date
    try:
        ud = datetime.strptime(unlock_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        print("❌ Date must be in YYYY-MM-DD format.", file=sys.stderr)
        sys.exit(1)

    if ud <= datetime.now(timezone.utc):
        print("❌ Unlock date must be in the future.", file=sys.stderr)
        sys.exit(1)

    f = _get_fernet(password)
    encrypted = f.encrypt(message.encode()).decode()

    capsule = {
        "id": hashlib.sha256(
            f"{unlock_date}{message}{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12],
        "title": title or "Untitled Capsule",
        "encrypted_message": encrypted,
        "unlock_date": unlock_date,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "opened": False,
    }

    capsules = _load_capsules()
    capsules.append(capsule)
    _save_capsules(capsules)

    print("🔒 Time capsule sealed!")
    print(f"   ID:          {capsule['id']}")
    print(f"   Title:       {capsule['title']}")
    print(f"   Unlock date: {unlock_date}")
    print(f"   Message len: {len(message)} chars")
    return capsule


def list_capsules(
    show_all: bool = False,
    password: str | None = None,  # noqa: ARG001
) -> list[dict]:
    """List all time capsules."""
    capsules = _load_capsules()
    if not capsules:
        print("📭 No time capsules found. Create one with `time-capsule seal`!")
        return []

    now = datetime.now(timezone.utc)
    print(f"\n{'='*60}")
    print(f"  📦 Time Capsules ({len(capsules)} total)")
    print(f"{'='*60}\n")

    for c in capsules:
        ud = datetime.strptime(c["unlock_date"], "%Y-%m-%d").replace(
            tzinfo=timezone.utc
        )
        is_openable = now >= ud
        is_opened = c.get("opened", False)

        if not show_all and is_opened:
            continue

        if is_opened:
            status = "✅ OPENED"
        elif is_openable:
            status = "🔓 READY TO OPEN"
        else:
            days_left = (ud - now).days
            status = f"🔒 Sealed ({days_left} days left)"

        print(f"  [{c['id']}]  {c['title']}")
        print(f"    Unlock: {c['unlock_date']}  |  {status}")
        print()

    return capsules


def open_capsule(
    capsule_id: str | None = None, password: str | None = None
) -> str | None:
    """Open an unlocked time capsule."""
    capsules = _load_capsules()
    now = datetime.now(timezone.utc)
    f = _get_fernet(password)

    # Find openable capsules
    openable = []
    for c in capsules:
        ud = datetime.strptime(c["unlock_date"], "%Y-%m-%d").replace(
            tzinfo=timezone.utc
        )
        if now >= ud and not c.get("opened", False):
            openable.append(c)

    if not openable:
        print("🔒 No capsules are ready to open yet. Check back later!")
        return None

    # If ID specified, find it; otherwise open the oldest one
    if capsule_id:
        target = next((c for c in openable if c["id"] == capsule_id), None)
        if not target:
            print(f"❌ No openable capsule with ID '{capsule_id}'.", file=sys.stderr)
            sys.exit(1)
    else:
        target = openable[0]

    try:
        decrypted = f.decrypt(target["encrypted_message"].encode()).decode()
    except Exception:  # noqa: BLE001
        print("❌ Failed to decrypt. Wrong password?", file=sys.stderr)
        sys.exit(1)

    # Mark as opened
    for c in capsules:
        if c["id"] == target["id"]:
            c["opened"] = True
            c["opened_at"] = now.isoformat()
    _save_capsules(capsules)

    print(f"\n{'='*60}")
    print(f"  💌 Time Capsule: {target['title']}")
    print(f"  Sealed:   {target['created_at'][:10]}")
    print(f"  Unlocked: {target['unlock_date']}")
    print(f"{'='*60}\n")
    print(f"  {decrypted}\n")
    print(f"{'='*60}\n")

    return decrypted


def delete_capsule(capsule_id: str) -> bool:
    """Delete a time capsule by ID."""
    capsules = _load_capsules()
    filtered = [c for c in capsules if c["id"] != capsule_id]
    if len(filtered) == len(capsules):
        print(f"❌ No capsule with ID '{capsule_id}'.", file=sys.stderr)
        sys.exit(1)
    _save_capsules(filtered)
    print(f"🗑️  Capsule {capsule_id} deleted.")
    return True


def check(
    password: str | None = None,  # noqa: ARG001
) -> list[dict]:
    """Check for newly opened capsules (for cron jobs)."""
    capsules = _load_capsules()
    now = datetime.now(timezone.utc)
    newly_openable = []

    for c in capsules:
        if c.get("opened", False):
            continue
        ud = datetime.strptime(c["unlock_date"], "%Y-%m-%d").replace(
            tzinfo=timezone.utc
        )
        if now >= ud:
            newly_openable.append(c)

    if newly_openable:
        print(f"🎉 {len(newly_openable)} time capsule(s) ready to open!")
        for c in newly_openable:
            print(f"   → [{c['id']}] {c['title']} (unlock: {c['unlock_date']})")
        print("\nRun `time-capsule open` to read them.")
    else:
        print("No capsules ready to open.")

    return newly_openable


def main():
    """Entry point for the time-capsule CLI."""
    parser = argparse.ArgumentParser(
        prog="time-capsule",
        description="🔒 Write encrypted messages to your future self.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  time-capsule seal "Dear future me..." 2027-01-01 --title "New Year"
  time-capsule list
  time-capsule open
  time-capsule check
  time-capsule delete abc123def456
        """,
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # seal
    seal_parser = subparsers.add_parser("seal", help="Seal a new time capsule")
    seal_parser.add_argument("message", help="Your message to the future")
    seal_parser.add_argument(
        "unlock_date", help="Date to unlock (YYYY-MM-DD)"
    )
    seal_parser.add_argument("--title", "-t", default="", help="Capsule title")
    seal_parser.add_argument(
        "--password", "-p", default=None, help="Encryption password"
    )

    # list
    list_parser = subparsers.add_parser("list", help="List all time capsules")
    list_parser.add_argument(
        "--all", "-a", action="store_true", help="Show opened capsules too"
    )
    list_parser.add_argument(
        "--password", "-p", default=None, help="Encryption password"
    )

    # open
    open_parser = subparsers.add_parser("open", help="Open a ready capsule")
    open_parser.add_argument(
        "--id", "-i", default=None, help="Capsule ID to open"
    )
    open_parser.add_argument(
        "--password", "-p", default=None, help="Encryption password"
    )

    # delete
    del_parser = subparsers.add_parser("delete", help="Delete a capsule")
    del_parser.add_argument("id", help="Capsule ID to delete")

    # check
    check_parser = subparsers.add_parser(
        "check", help="Check for newly openable capsules"
    )
    check_parser.add_argument(
        "--password", "-p", default=None, help="Encryption password"
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    if args.command == "seal":
        create(args.message, args.unlock_date, args.title, args.password)
    elif args.command == "list":
        list_capsules(args.all, getattr(args, "password", None))
    elif args.command == "open":
        open_capsule(getattr(args, "id", None), args.password)
    elif args.command == "delete":
        delete_capsule(args.id)
    elif args.command == "check":
        check(getattr(args, "password", None))


if __name__ == "__main__":
    main()
