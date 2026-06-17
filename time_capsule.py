#!/usr/bin/env python3
"""time-capsule — Write encrypted messages to your future self."""

import argparse
import base64
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.fernet import Fernet

try:
    from rich.console import Console
    from rich.table import Table
    from rich import box

    HAS_RICH = True
except ImportError:
    HAS_RICH = False

DATA_DIR = Path.home() / ".time-capsule"
CAPSULES_FILE = DATA_DIR / "capsules.json"

console = Console() if HAS_RICH else None


def _get_fernet(password: str | None = None) -> Fernet:
    """Derive a Fernet key from a password or a stored key."""
    key_file = DATA_DIR / ".key"
    if password:
        key = base64.urlsafe_b64encode(hashlib.sha256(password.encode()).digest())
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


def _parse_date(date_str: str) -> datetime:
    """Parse a YYYY-MM-DD date string into a UTC datetime."""
    return datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)


def _format_delta(days: int) -> str:
    """Format a day delta into a human-readable string."""
    if days == 0:
        return "today"
    if days == 1:
        return "tomorrow"
    if days < 30:
        return f"{days} days"
    if days < 365:
        months = days // 30
        return f"{months} month{'s' if months > 1 else ''}"
    years = days // 365
    remaining_months = (days % 365) // 30
    if remaining_months == 0:
        return f"{years} year{'s' if years > 1 else ''}"
    return f"{years}y {remaining_months}m"


def create(
    message: str,
    unlock_date: str,
    title: str = "",
    password: str | None = None,
    tags: list[str] | None = None,
) -> dict:
    """Create a new time capsule."""
    # Validate date
    try:
        ud = _parse_date(unlock_date)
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
        "tags": tags or [],
    }

    capsules = _load_capsules()
    capsules.append(capsule)
    _save_capsules(capsules)

    if HAS_RICH:
        console.print("\n[bold green]🔒 Time capsule sealed![/bold green]")
        console.print(f"   [dim]ID:[/dim]          {capsule['id']}")
        console.print(f"   [dim]Title:[/dim]       {capsule['title']}")
        console.print(f"   [dim]Unlock date:[/dim] {unlock_date}")
        console.print(f"   [dim]Message len:[/dim] {len(message)} chars")
        if tags:
            console.print(f"   [dim]Tags:[/dim]        {', '.join(tags)}")
    else:
        print("🔒 Time capsule sealed!")
        print(f"   ID:          {capsule['id']}")
        print(f"   Title:       {capsule['title']}")
        print(f"   Unlock date: {unlock_date}")
        print(f"   Message len: {len(message)} chars")
        if tags:
            print(f"   Tags:        {', '.join(tags)}")

    return capsule


def list_capsules(
    show_all: bool = False,
    password: str | None = None,
    sort_by: str = "unlock_date",
    filter_tag: str | None = None,
    compact: bool = False,
) -> list[dict]:
    """List all time capsules."""
    capsules = _load_capsules()
    if not capsules:
        msg = "📭 No time capsules found. Create one with `time-capsule seal`!"
        if HAS_RICH:
            console.print(f"[yellow]{msg}[/yellow]")
        else:
            print(msg)
        return []

    now = datetime.now(timezone.utc)

    # Filter by tag if requested
    if filter_tag:
        capsules = [c for c in capsules if filter_tag in c.get("tags", [])]
        if not capsules:
            msg = f"📭 No time capsules with tag '{filter_tag}'."
            if HAS_RICH:
                console.print(f"[yellow]{msg}[/yellow]")
            else:
                print(msg)
            return []

    # Filter out opened unless show_all
    display_capsules = capsules if show_all else [c for c in capsules if not c.get("opened", False)]

    # Sort
    if sort_by == "unlock_date":
        display_capsules.sort(key=lambda c: c["unlock_date"])
    elif sort_by == "created":
        display_capsules.sort(key=lambda c: c.get("created_at", ""), reverse=True)
    elif sort_by == "title":
        display_capsules.sort(key=lambda c: c["title"].lower())
    elif sort_by == "id":
        display_capsules.sort(key=lambda c: c["id"])

    if not display_capsules:
        msg = "📭 No capsules to display (all opened). Use --all to see opened ones."
        if HAS_RICH:
            console.print(f"[yellow]{msg}[/yellow]")
        else:
            print(msg)
        return []

    if HAS_RICH and not compact:
        # Rich table output
        table = Table(
            title=f"📦 Time Capsules ({len(display_capsules)} shown)",
            box=box.ROUNDED,
            show_lines=False,
            title_style="bold cyan",
        )
        table.add_column("ID", style="dim", width=14)
        table.add_column("Title", style="bold", min_width=20)
        table.add_column("Unlock Date", width=14)
        table.add_column("Status", width=20)
        table.add_column("Tags", style="green", min_width=10)

        for c in display_capsules:
            ud = _parse_date(c["unlock_date"])
            is_openable = now >= ud
            is_opened = c.get("opened", False)

            if is_opened:
                status = "[green]✅ OPENED[/green]"
            elif is_openable:
                status = "[bold yellow]🔓 READY TO OPEN[/bold yellow]"
            else:
                days_left = (ud - now).days
                status = f"[red]🔒 {_format_delta(days_left)}[/red]"

            tags_str = ", ".join(c.get("tags", [])) or "—"
            table.add_row(
                c["id"],
                c["title"],
                c["unlock_date"],
                status,
                tags_str,
            )

        console.print()
        console.print(table)

    elif compact:
        # Compact one-line format
        label = f"Time Capsules ({len(display_capsules)} shown)"
        if HAS_RICH:
            console.print(f"\n[bold cyan]📦 {label}[/bold cyan]\n")
        else:
            print(f"\n📦 {label}\n")

        for c in display_capsules:
            ud = _parse_date(c["unlock_date"])
            is_openable = now >= ud
            is_opened = c.get("opened", False)

            if is_opened:
                status = "✅" if not HAS_RICH else "[green]✅[/green]"
            elif is_openable:
                status = "🔓" if not HAS_RICH else "[yellow]🔓[/yellow]"
            else:
                days_left = (ud - now).days
                status = f"🔒 {_format_delta(days_left)}"

            line = f"  {c['id']}  {c['title']!r}  →  {c['unlock_date']}  {status}"
            if HAS_RICH:
                console.print(line)
            else:
                print(line)
        print()

    else:
        # Plain text rich-width output
        print(f"\n{'=' * 60}")
        print(f"  📦 Time Capsules ({len(display_capsules)} shown)")
        print(f"{'=' * 60}\n")

        for c in display_capsules:
            ud = _parse_date(c["unlock_date"])
            is_openable = now >= ud
            is_opened = c.get("opened", False)

            if is_opened:
                status = "✅ OPENED"
            elif is_openable:
                status = "🔓 READY TO OPEN"
            else:
                days_left = (ud - now).days
                status = f"🔒 Sealed ({_format_delta(days_left)} left)"

            tags_str = f"  |  🏷️  {', '.join(c.get('tags', []))}" if c.get("tags") else ""
            print(f"  [{c['id']}]  {c['title']}")
            print(f"    Unlock: {c['unlock_date']}  |  {status}{tags_str}")
            print()

    return display_capsules


def open_capsule(capsule_id: str | None = None, password: str | None = None) -> str | None:
    """Open an unlocked time capsule."""
    capsules = _load_capsules()
    now = datetime.now(timezone.utc)
    f = _get_fernet(password)

    # Find openable capsules
    openable = []
    for c in capsules:
        ud = _parse_date(c["unlock_date"])
        if now >= ud and not c.get("opened", False):
            openable.append(c)

    if not openable:
        msg = "🔒 No capsules are ready to open yet. Check back later!"
        if HAS_RICH:
            console.print(f"[yellow]{msg}[/yellow]")
        else:
            print(msg)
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

    if HAS_RICH:
        console.print()
        console.print("=" * 60)
        console.print(f"  [bold magenta]💌 Time Capsule:[/bold magenta] {target['title']}")
        console.print(f"  [dim]Sealed:[/dim]   {target['created_at'][:10]}")
        console.print(f"  [dim]Unlocked:[/dim] {target['unlock_date']}")
        console.print("=" * 60)
        console.print()
        console.print(f"  {decrypted}")
        console.print()
        console.print("=" * 60)
        console.print()
    else:
        print(f"\n{'=' * 60}")
        print(f"  💌 Time Capsule: {target['title']}")
        print(f"  Sealed:   {target['created_at'][:10]}")
        print(f"  Unlocked: {target['unlock_date']}")
        print(f"{'=' * 60}\n")
        print(f"  {decrypted}\n")
        print(f"{'=' * 60}\n")

    return decrypted


def edit_capsule(
    capsule_id: str,
    new_message: str | None = None,
    new_title: str | None = None,
    new_unlock_date: str | None = None,
    password: str | None = None,
) -> dict | None:
    """Edit an existing sealed capsule (message, title, or unlock date)."""
    capsules = _load_capsules()
    f = _get_fernet(password)

    target = next((c for c in capsules if c["id"] == capsule_id), None)
    if not target:
        print(f"❌ No capsule with ID '{capsule_id}'.", file=sys.stderr)
        sys.exit(1)

    if target.get("opened", False):
        print("❌ Cannot edit an already opened capsule.", file=sys.stderr)
        sys.exit(1)

    # Decrypt existing message if we need to re-encrypt
    if new_message:
        try:
            f.decrypt(target["encrypted_message"].encode()).decode()
        except Exception:  # noqa: BLE001
            print("❌ Failed to decrypt. Wrong password?", file=sys.stderr)
            sys.exit(1)

    if new_unlock_date:
        try:
            ud = _parse_date(new_unlock_date)
        except ValueError:
            print("❌ Date must be in YYYY-MM-DD format.", file=sys.stderr)
            sys.exit(1)
        if ud <= datetime.now(timezone.utc):
            print("❌ Unlock date must be in the future.", file=sys.stderr)
            sys.exit(1)
        target["unlock_date"] = new_unlock_date

    if new_title:
        target["title"] = new_title

    if new_message:
        encrypted = f.encrypt(new_message.encode()).decode()
        target["encrypted_message"] = encrypted

    _save_capsules(capsules)

    if HAS_RICH:
        console.print(f"[bold green]✏️  Capsule {capsule_id} updated![/bold green]")
        if new_title:
            console.print(f"   [dim]New title:[/dim] {new_title}")
        if new_unlock_date:
            console.print(f"   [dim]New unlock date:[/dim] {new_unlock_date}")
        if new_message:
            console.print(f"   [dim]Message updated[/dim] ({len(new_message)} chars)")
    else:
        print(f"✏️  Capsule {capsule_id} updated!")
        if new_title:
            print(f"   New title: {new_title}")
        if new_unlock_date:
            print(f"   New unlock date: {new_unlock_date}")
        if new_message:
            print(f"   Message updated ({len(new_message)} chars)")

    return target


def delete_capsule(capsule_id: str) -> bool:
    """Delete a time capsule by ID."""
    capsules = _load_capsules()
    filtered = [c for c in capsules if c["id"] != capsule_id]
    if len(filtered) == len(capsules):
        print(f"❌ No capsule with ID '{capsule_id}'.", file=sys.stderr)
        sys.exit(1)
    _save_capsules(filtered)
    msg = f"🗑️  Capsule {capsule_id} deleted."
    if HAS_RICH:
        console.print(f"[red]{msg}[/red]")
    else:
        print(msg)
    return True


def check(password: str | None = None) -> list[dict]:
    """Check for newly opened capsules (for cron jobs)."""
    capsules = _load_capsules()
    now = datetime.now(timezone.utc)
    newly_openable = []

    for c in capsules:
        if c.get("opened", False):
            continue
        ud = _parse_date(c["unlock_date"])
        if now >= ud:
            newly_openable.append(c)

    if newly_openable:
        if HAS_RICH:
            console.print(f"[bold yellow]🎉 {len(newly_openable)} time capsule(s) ready to open![/bold yellow]")
            for c in newly_openable:
                console.print(f"   → [dim][{c['id']}][/dim] {c['title']} (unlock: {c['unlock_date']})")
            console.print("\nRun [bold]`time-capsule open`[/bold] to read them.")
        else:
            print(f"🎉 {len(newly_openable)} time capsule(s) ready to open!")
            for c in newly_openable:
                print(f"   → [{c['id']}] {c['title']} (unlock: {c['unlock_date']})")
            print("\nRun `time-capsule open` to read them.")
    else:
        msg = "No capsules ready to open."
        if HAS_RICH:
            console.print(f"[dim]{msg}[/dim]")
        else:
            print(msg)

    return newly_openable


def stats() -> dict:
    """Show statistics about your time capsules."""
    capsules = _load_capsules()
    now = datetime.now(timezone.utc)

    total = len(capsules)
    opened = sum(1 for c in capsules if c.get("opened", False))
    sealed = total - opened
    openable = sum(
        1
        for c in capsules
        if not c.get("opened", False) and now >= _parse_date(c["unlock_date"])
    )

    # Find next unlock date
    future_sealed = [c for c in capsules if not c.get("opened", False) and _parse_date(c["unlock_date"]) > now]
    next_unlock = min((c["unlock_date"] for c in future_sealed), default=None)
    days_until = None
    if next_unlock:
        days_until = (_parse_date(next_unlock) - now).days

    # Collect all tags
    all_tags: dict[str, int] = {}
    for c in capsules:
        for tag in c.get("tags", []):
            all_tags[tag] = all_tags.get(tag, 0) + 1

    result = {
        "total": total,
        "opened": opened,
        "sealed": sealed,
        "openable": openable,
        "next_unlock": next_unlock,
        "days_until": days_until,
        "tags": all_tags,
    }

    if HAS_RICH:
        console.print()
        console.print("[bold cyan]📊 Time Capsule Statistics[/bold cyan]\n")
        console.print(f"  [dim]Total capsules:[/dim]    {total}")
        console.print(f"  [dim]Opened:[/dim]            {opened}")
        console.print(f"  [dim]Still sealed:[/dim]      {sealed}")
        if openable > 0:
            console.print(f"  [bold yellow]🔓 Ready to open:[/bold yellow]  {openable}")
        if next_unlock:
            console.print(f"  [dim]Next unlock:[/dim]       {next_unlock} ({_format_delta(days_until)})")
        else:
            console.print("  [dim]Next unlock:[/dim]       None scheduled")
        if all_tags:
            console.print(f"\n  [dim]Tags:[/dim]")
            for tag, count in sorted(all_tags.items(), key=lambda x: -x[1]):
                console.print(f"    🏷️  {tag}: {count} capsule{'s' if count > 1 else ''}")
        console.print()
    else:
        print("\n📊 Time Capsule Statistics\n")
        print(f"  Total capsules:    {total}")
        print(f"  Opened:            {opened}")
        print(f"  Still sealed:      {sealed}")
        if openable > 0:
            print(f"  🔓 Ready to open:  {openable}")
        if next_unlock:
            print(f"  Next unlock:       {next_unlock} ({_format_delta(days_until)})")
        else:
            print("  Next unlock:       None scheduled")
        if all_tags:
            print("\n  Tags:")
            for tag, count in sorted(all_tags.items(), key=lambda x: -x[1]):
                print(f"    🏷️  {tag}: {count} capsule{'s' if count > 1 else ''}")
        print()

    return result


def export_capsules(output_path: str, password: str | None = None) -> Path:
    """Export capsule metadata (not decrypted messages) to a JSON file."""
    capsules = _load_capsules()
    export_data = []
    for c in capsules:
        entry = {
            "id": c["id"],
            "title": c["title"],
            "unlock_date": c["unlock_date"],
            "created_at": c.get("created_at", ""),
            "opened": c.get("opened", False),
            "opened_at": c.get("opened_at", ""),
            "tags": c.get("tags", []),
            "message_length": len(c.get("encrypted_message", "")),
        }
        export_data.append(entry)

    out = Path(output_path)
    out.write_text(json.dumps(export_data, indent=2))

    if HAS_RICH:
        console.print(f"[green]📤 Exported {len(export_data)} capsules to {out}[/green]")
    else:
        print(f"📤 Exported {len(export_data)} capsules to {out}")

    return out


def main():
    """Entry point for the time-capsule CLI."""
    parser = argparse.ArgumentParser(
        prog="time-capsule",
        description="🔒 Write encrypted messages to your future self.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  time-capsule seal "Dear future me..." 2027-01-01 --title "New Year" --tags personal goals
  time-capsule list
  time-capsule list --sort created --compact
  time-capsule list --filter-tag personal
  time-capsule open
  time-capsule edit abc123def456 --title "Updated Title"
  time-capsule edit abc123def456 --message "New message..."
  time-capsule stats
  time-capsule check
  time-capsule export capsules-backup.json
  time-capsule delete abc123def456
        """,
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # seal
    seal_parser = subparsers.add_parser("seal", help="Seal a new time capsule")
    seal_parser.add_argument("message", help="Your message to the future")
    seal_parser.add_argument("unlock_date", help="Date to unlock (YYYY-MM-DD)")
    seal_parser.add_argument("--title", "-t", default="", help="Capsule title")
    seal_parser.add_argument("--password", "-p", default=None, help="Encryption password")
    seal_parser.add_argument(
        "--tags", nargs="*", default=[], help="Tags for categorizing capsules"
    )

    # list
    list_parser = subparsers.add_parser("list", help="List all time capsules")
    list_parser.add_argument(
        "--all", "-a", action="store_true", help="Show opened capsules too"
    )
    list_parser.add_argument(
        "--password", "-p", default=None, help="Encryption password"
    )
    list_parser.add_argument(
        "--sort",
        "-s",
        choices=["unlock_date", "created", "title", "id"],
        default="unlock_date",
        help="Sort order (default: unlock_date)",
    )
    list_parser.add_argument(
        "--filter-tag", default=None, help="Filter capsules by tag"
    )
    list_parser.add_argument(
        "--compact", "-c", action="store_true", help="Compact one-line format"
    )

    # open
    open_parser = subparsers.add_parser("open", help="Open a ready capsule")
    open_parser.add_argument("--id", "-i", default=None, help="Capsule ID to open")
    open_parser.add_argument("--password", "-p", default=None, help="Encryption password")

    # edit
    edit_parser = subparsers.add_parser("edit", help="Edit a sealed capsule")
    edit_parser.add_argument("id", help="Capsule ID to edit")
    edit_parser.add_argument("--title", "-t", default=None, help="New title")
    edit_parser.add_argument("--message", "-m", default=None, help="New message")
    edit_parser.add_argument("--unlock-date", "-d", default=None, help="New unlock date (YYYY-MM-DD)")
    edit_parser.add_argument("--password", "-p", default=None, help="Encryption password")

    # delete
    del_parser = subparsers.add_parser("delete", help="Delete a capsule")
    del_parser.add_argument("id", help="Capsule ID to delete")

    # check
    check_parser = subparsers.add_parser("check", help="Check for newly openable capsules")
    check_parser.add_argument("--password", "-p", default=None, help="Encryption password")

    # stats
    subparsers.add_parser("stats", help="Show capsule statistics")

    # export
    export_parser = subparsers.add_parser("export", help="Export capsule metadata to JSON")
    export_parser.add_argument("output", help="Output file path")
    export_parser.add_argument("--password", "-p", default=None, help="Encryption password")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    if args.command == "seal":
        create(
            args.message,
            args.unlock_date,
            args.title,
            args.password,
            args.tags,
        )
    elif args.command == "list":
        list_capsules(
            args.all,
            getattr(args, "password", None),
            args.sort,
            args.filter_tag,
            args.compact,
        )
    elif args.command == "open":
        open_capsule(getattr(args, "id", None), args.password)
    elif args.command == "edit":
        edit_capsule(
            args.id,
            getattr(args, "message", None),
            getattr(args, "title", None),
            getattr(args, "unlock_date", None),
            args.password,
        )
    elif args.command == "delete":
        delete_capsule(args.id)
    elif args.command == "check":
        check(getattr(args, "password", None))
    elif args.command == "stats":
        stats()
    elif args.command == "export":
        export_capsules(args.output, getattr(args, "password", None))


if __name__ == "__main__":
    main()
