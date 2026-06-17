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

### List Your Capsules

```bash
time-capsule list
```

```
============================================================
  📦 Time Capsules (2 total)
============================================================

  [a3f8b2c9d1e4]  New Year's Resolution
    Unlock: 2027-01-01  |  🔒 Sealed (180 days left)

  [b7e1c4d5f6a8]  Birthday Surprise
    Unlock: 2026-12-25  |  🔓 READY TO OPEN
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
```

## 🎯 Features

- 🔐 **Encrypted storage** — Messages are encrypted with Fernet symmetric encryption
- 📅 **Date-locked** — Capsules can only be opened on or after the unlock date
- 💻 **CLI-first** — Beautiful terminal output with emoji indicators
- 🔑 **Optional password** — Add an extra layer of security
- ✅ **Cron-friendly** — `time-capsule check` is perfect for automated daily checks
- 🪶 **Lightweight** — Single dependency (`cryptography`), stores data locally
- 🔒 **Private** — All data stored in `~/.time-capsule/` with 600 permissions

## 🛠️ Tech Stack

- Python 3.10+
- [cryptography](https://cryptography.io/) for Fernet encryption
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
