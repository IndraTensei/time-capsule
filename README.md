# Time Capsule 🔒

> Write encrypted messages to your future self.

**Time Capsule** is a beautiful, simple CLI tool that lets you seal encrypted messages that can only be opened on a date you choose. Write a letter to your future self, create a surprise for a friend's birthday, or set up a reminder that feels like opening a treasure chest.

## ✨ Why Time Capsule?

Ever wanted to send a message to the future? Maybe:
- A letter to yourself on New Year's Day
- A surprise message for a friend's birthday
- A reminder of your goals 6 months from now
- A time-locked secret

Time Capsule makes this magical. Your messages are encrypted and stored locally — they can't be read until the unlock date arrives.

## 🚀 Installation

```bash
pip install time-capsule
```

Or install from source:

```bash
git clone https://github.com/IndraTensei/time-capsule.git
cd time-capsule
pip install -e .
```

## 📖 Usage

### Seal a Time Capsule

```bash
time-capsule seal "Dear future me, I hope you finally learned to cook!" 2027-01-01 --title "New Year's Resolution"
```

Output:
```
🔒 Time capsule sealed!
   ID:          a3f8b2c9d1e4
   Title:       New Year's Resolution
   Unlock date: 2027-01-01
   Message len: 51 chars
```

#### Tag Your Capsules

Organize capsules with tags for easy filtering:

```bash
time-capsule seal "Remember this feeling!" 2027-06-01 --title "Graduation" --tags personal milestone
```

### List Your Capsules

```bash
time-capsule list
```

```
============================================================
  📦 Time Capsules (2 total)
============================================================

  [a3f8b2c9d1e4]  New Year's Resolution
    Unlock: 2027-01-01  |  🔒 Sealed (6 months left)

  [b7e1c4d5f6a8]  Birthday Surprise
    Unlock: 2026-12-25  |  🔓 READY TO OPEN
```

#### Sorting & Filtering

```bash
# Sort by creation date, title, or ID
time-capsule list --sort created
time-capsule list --sort title

# Filter by tag
time-capsule list --filter-tag personal

# Compact one-line format
time-capsule list --compact

# Show opened capsules too
time-capsule list --all
```

### Open a Ready Capsule

```bash
time-capsule open
```

```
============================================================
  💌 Time Capsule: Birthday Surprise
  Sealed:   2026-06-17
  Unlocked: 2026-12-25
============================================================

  Happy birthday! Remember this day? You sealed this 6 months ago!

============================================================
```

### Edit a Sealed Capsule

Made a mistake or changed your mind? Edit any capsule that hasn't been opened yet:

```bash
# Change the title
time-capsule edit a3f8b2c9d1e4 --title "Updated Title"

# Change the message
time-capsule edit a3f8b2c9d1e4 --message "New and improved message!"

# Change the unlock date
time-capsule edit a3f8b2c9d1e4 --unlock-date 2028-01-01

# All at once
time-capsule edit a3f8b2c9d1e4 --title "New Title" --message "New msg" --unlock-date 2028-06-01
```

### View Statistics

```bash
time-capsule stats
```

```
📊 Time Capsule Statistics

  Total capsules:    5
  Opened:            2
  Still sealed:      3
  🔓 Ready to open:  1
  Next unlock:       2026-12-25 (6 months)

  Tags:
    🏷️  personal: 3 capsules
    🏷️  goals: 2 capsules
```

### Export Capsule Metadata

Export a JSON backup of your capsule metadata (not decrypted messages):

```bash
time-capsule export capsules-backup.json
```

### Check for Newly Openable Capsules

```bash
time-capsule check
```

Perfect for cron jobs! Set up a daily check:

```bash
# Add to crontab
0 9 * * * /usr/local/bin/time-capsule check
```

### Delete a Capsule

```bash
time-capsule delete a3f8b2c9d1e4
```

### Use a Password

Add an extra layer of encryption with a password:

```bash
time-capsule seal "My secret..." 2027-06-01 --password "supersecret"
time-capsule open --password "supersecret"
time-capsule edit a3f8b2c9d1e4 --title "New" --password "supersecret"
```

## 🎯 Features

- 🔐 **Encrypted storage** — Messages are encrypted with Fernet symmetric encryption
- 📅 **Date-locked** — Capsules can only be opened on or after the unlock date
- 💻 **CLI-first** — Beautiful terminal output with emoji indicators and rich tables
- 🔑 **Optional password** — Add an extra layer of security
- ✅ **Cron-friendly** — `time-capsule check` is perfect for automated daily checks
- 🪶 **Lightweight** — Minimal dependencies, stores data locally
- 🔒 **Private** — All data stored in `~/.time-capsule/` with 600 permissions
- ✏️ **Editable** — Edit title, message, or unlock date of sealed capsules
- 🏷️ **Tagging** — Organize capsules with tags and filter by them
- 📊 **Statistics** — View stats about your capsule collection
- 📤 **Export** — Export capsule metadata to JSON for backup
- 🎨 **Rich output** — Beautiful colored tables when `rich` is installed (graceful fallback)

## 🛠️ Tech Stack

- Python 3.10+
- [cryptography](https://cryptography.io/) for Fernet encryption
- [rich](https://rich.readthedocs.io/) for beautiful terminal output (optional but recommended)
- Zero configuration — works out of the box

## 📁 Data Storage

All data is stored locally in `~/.time-capsule/`:
- `capsules.json` — Your encrypted capsules (permission 600)
- `.key` — Auto-generated encryption key (permission 600)

## 🤝 Contributing

Contributions are welcome! Here's how:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

Please make sure your code is clean and well-documented.

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

Made with ❤️ by IndraTensei
